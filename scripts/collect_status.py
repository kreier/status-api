#!/usr/bin/env python3
import csv
import json
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

OWNER = "kreier"
CSV_PATH = Path("data/pages_workflows.csv")
EXCLUDED_FORKS_PATH = Path("data/excluded_forks.txt")
OUT_PATH = Path("docs/data/status_cache.json")
MAX_WORKERS = 16
TIMEOUT_SECONDS = 10

# Upstream-hosted forks whose official site lives outside kreier.github.io
UPSTREAM_OVERRIDES: dict[str, dict[str, str]] = {}


def fetch_upstream_release(upstream_repo: str) -> tuple[str | None, str | None]:
    url = f"https://api.github.com/repos/{upstream_repo}/releases/latest"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": f"{OWNER}-status-api-collector/1.0",
            "Accept": "application/vnd.github+json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS) as resp:
            rel = json.loads(resp.read().decode("utf-8"))
            return rel.get("tag_name"), rel.get("html_url")
    except Exception:
        return None, None


def load_excluded_forks() -> set[str]:
    if not EXCLUDED_FORKS_PATH.exists():
        return set()
    excluded = set()
    for raw in EXCLUDED_FORKS_PATH.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if line:
            excluded.add(line)
    return excluded


def fetch_repo_status(row: dict[str, str]) -> dict:
    repo = row["repo"]
    archived = row.get("archived", "").strip().lower() == "true"
    is_fork = row.get("fork", "").strip().lower() == "true"
    license_id = row.get("license", "").strip() or None
    if repo in UPSTREAM_OVERRIDES:
        ov = UPSTREAM_OVERRIDES[repo]
        site_url = ov["site_url"]
        upstream_repo = ov["upstream_repo"]
        tag, rel_url = fetch_upstream_release(upstream_repo)
        return {
            "repo": repo,
            "site_url": site_url,
            "status_url": rel_url or f"https://github.com/{upstream_repo}/releases",
            "csv_build_type": row.get("build_type", ""),
            "source_branch_or_path": row.get("source_branch_or_path", ""),
            "archived": archived,
            "fork": is_fork,
            "license": license_id,
            "http_status": None,
            "ok": False,
            "upstream_only": True,
            "upstream_repo": upstream_repo,
            "upstream_version": tag,
            "upstream_release_url": rel_url,
            "latency_ms": None,
            "error": None,
            "data": None,
        }
    if repo.lower() == f"{OWNER.lower()}.github.io":
        site_url = f"https://{OWNER}.github.io/"
    else:
        site_url = f"https://{OWNER}.github.io/{repo}/"
    status_url = f"{site_url}api/v1/status.json"
    start = time.monotonic()

    entry = {
        "repo": repo,
        "site_url": site_url,
        "status_url": status_url,
        "csv_build_type": row.get("build_type", ""),
        "source_branch_or_path": row.get("source_branch_or_path", ""),
        "archived": archived,
        "fork": is_fork,
        "license": license_id,
        "http_status": None,
        "ok": False,
        "latency_ms": None,
        "error": None,
        "data": None,
    }

    req = urllib.request.Request(
        status_url,
        headers={"User-Agent": f"{OWNER}-status-api-collector/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS) as resp:
            body = resp.read().decode("utf-8")
            entry["http_status"] = resp.status
            entry["latency_ms"] = round((time.monotonic() - start) * 1000)
            parsed = json.loads(body)
            entry["data"] = parsed
            if isinstance(parsed, dict) and parsed.get("archived") is True:
                entry["archived"] = True
            entry["ok"] = True
    except urllib.error.HTTPError as exc:
        entry["http_status"] = exc.code
        entry["latency_ms"] = round((time.monotonic() - start) * 1000)
        entry["error"] = f"HTTP {exc.code}"
    except Exception as exc:
        entry["latency_ms"] = round((time.monotonic() - start) * 1000)
        entry["error"] = str(exc)

    return entry


def main() -> None:
    if not CSV_PATH.exists():
        raise FileNotFoundError(f"Missing inventory CSV: {CSV_PATH}")

    with CSV_PATH.open("r", encoding="utf-8", newline="") as f:
        rows = [
            row for row in csv.DictReader(f)
            if row.get("has_pages", "").lower() == "true"
        ]

    results = []
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        futures = [pool.submit(fetch_repo_status, row) for row in rows]
        for fut in as_completed(futures):
            results.append(fut.result())

    results.sort(key=lambda item: (not item["ok"], item["repo"].lower()))

    excluded_names = load_excluded_forks()
    main_results = [r for r in results if r["repo"] not in excluded_names]
    excluded_results = [r for r in results if r["repo"] in excluded_names]

    ok_items = [r for r in main_results if r["ok"] and isinstance(r["data"], dict)]
    archived_items = [r for r in main_results if r.get("archived")]
    total_size_bytes = sum(
        (r["data"].get("stats") or {}).get("total_size_bytes", 0)
        for r in ok_items
    )
    total_commits = sum(r["data"].get("commit_count", 0) for r in ok_items)

    payload = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "owner": OWNER,
        "summary": {
            "total_pages_repos": len(main_results),
            "active_endpoints": len(ok_items),
            "missing_or_error": len(main_results) - len(ok_items),
            "archived_repos": len(archived_items),
            "excluded_forks": len(excluded_results),
            "total_commits_reported": total_commits,
            "total_size_bytes_reported": total_size_bytes,
        },
        "repositories": main_results,
        "excluded_forks": excluded_results,
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(
        f"Collected {len(ok_items)}/{len(main_results)} active endpoints "
        f"(+{len(excluded_results)} excluded forks) -> {OUT_PATH}"
    )


if __name__ == "__main__":
    main()
