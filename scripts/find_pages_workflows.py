#!/usr/bin/env python3
import csv
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

OWNER = "kreier"
OUT_DIR = Path("data")
REPO_CSV = OUT_DIR / "pages_workflows.csv"
STATS_CSV = OUT_DIR / "statistics.csv"

PAGES_PATTERN = re.compile(
    r"actions/deploy-pages|upload-pages-artifact|"
    r"peaceiris/actions-gh-pages|github-pages-deploy-action|gh-pages"
)


def gh_api(endpoint: str, paginate: bool = False, raw: bool = False, include_headers: bool = False) -> str:
    cmd = ["gh", "api", endpoint]
    if paginate:
        cmd.append("--paginate")
    if include_headers:
        cmd.append("-i")
    if raw:
        cmd.extend(["-H", "Accept: application/vnd.github.raw"])

    res = subprocess.run(cmd, capture_output=True, text=True)
    return res.stdout if res.returncode == 0 else ""


def get_commit_count(repo: str, default_branch: str) -> int:
    # Fast path: read total pages from REST Link header with per_page=1
    headers_and_body = gh_api(f"repos/{OWNER}/{repo}/commits?sha={default_branch}&per_page=1", include_headers=True)
    if not headers_and_body:
        return 0

    match = re.search(r'[?&]page=(\d+)>;\s*rel="last"', headers_and_body, re.IGNORECASE)
    if match:
        return int(match.group(1))

    # Fallback for empty repos or repos with 1 commit (no Link header)
    body = gh_api(f"repos/{OWNER}/{repo}/commits?sha={default_branch}&per_page=1")
    try:
        return len(json.loads(body))
    except json.JSONDecodeError:
        return 0


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Fetching repository list from GitHub API...", flush=True)
    raw_repos = gh_api("user/repos?affiliation=owner&per_page=100", paginate=True)
    repos = []
    decoder = json.JSONDecoder()
    idx = 0
    while idx < len(raw_repos):
        while idx < len(raw_repos) and raw_repos[idx].isspace():
            idx += 1
        if idx >= len(raw_repos):
            break
        chunk, idx = decoder.raw_decode(raw_repos, idx)
        repos.extend(chunk)

    repos.sort(key=lambda r: r["name"].lower())
    total = len(repos)
    print(f"Found {total} owned repositories. Starting audit...\n", flush=True)

    stats = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "total_repositories": 0,
        "public_repositories": 0,
        "private_repositories": 0,
        "pages_enabled": 0,
        "pages_workflow_mode": 0,
        "pages_legacy_mode": 0,
        "pages_multiple_workflows": 0,
        "pages_archived": 0,
        "pages_forks": 0,
        "total_public_commits": 0,
    }

    with REPO_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "repo", "created_at", "commits", "has_pages",
            "build_type", "source_branch_or_path", "pages_workflows",
            "archived", "fork", "license"
        ])

        for i, r in enumerate(repos, start=1):
            stats["total_repositories"] += 1

            # Count private repos without printing or writing their names/metadata
            if r.get("private"):
                stats["private_repositories"] += 1
                print(f"[{i}/{total}] Skipping private repository (counted only)", flush=True)
                continue

            stats["public_repositories"] += 1
            repo = r["name"]
            created_at = r.get("created_at", "")
            has_pages = bool(r.get("has_pages", False))
            archived = bool(r.get("archived", False))
            is_fork = bool(r.get("fork", False))
            lic_obj = r.get("license") or {}
            license_id = lic_obj.get("spdx_id") or ""
            default_branch = r.get("default_branch") or "main"

            print(f"[{i}/{total}] Currently examining {repo}...", flush=True)

            commits = get_commit_count(repo, default_branch)
            stats["total_public_commits"] += commits

            build_type = "none"
            source_info = ""
            matched_wfs = []

            if has_pages:
                stats["pages_enabled"] += 1
                if archived:
                    stats["pages_archived"] += 1
                if is_fork:
                    stats["pages_forks"] += 1
                pages_raw = gh_api(f"repos/{OWNER}/{repo}/pages")
                if pages_raw:
                    try:
                        p = json.loads(pages_raw)
                        build_type = p.get("build_type") or "unknown"
                        src = p.get("source") or {}
                        branch = src.get("branch", "")
                        path = src.get("path", "")
                        source_info = f"{branch}:{path}" if path else branch
                    except json.JSONDecodeError:
                        build_type = "unknown"

                if build_type == "workflow":
                    stats["pages_workflow_mode"] += 1
                elif build_type == "legacy":
                    stats["pages_legacy_mode"] += 1

                wf_raw = gh_api(f"repos/{OWNER}/{repo}/contents/.github/workflows")
                if wf_raw:
                    try:
                        entries = json.loads(wf_raw)
                        wf_names = [
                            e["name"] for e in entries
                            if isinstance(e, dict) and e.get("name", "").endswith((".yml", ".yaml"))
                        ]
                        for wf in wf_names:
                            content = gh_api(f"repos/{OWNER}/{repo}/contents/.github/workflows/{wf}", raw=True)
                            if PAGES_PATTERN.search(content):
                                matched_wfs.append(wf)
                    except json.JSONDecodeError:
                        pass

                if len(matched_wfs) > 1:
                    stats["pages_multiple_workflows"] += 1

            writer.writerow([
                repo,
                created_at,
                commits,
                str(has_pages).lower(),
                build_type,
                source_info,
                ";".join(matched_wfs) if matched_wfs else "none",
                str(archived).lower(),
                str(is_fork).lower(),
                license_id,
            ])

    with STATS_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["metric", "value"])
        for k, v in stats.items():
            writer.writerow([k, v])

    print(f"\nDone. Summary ({STATS_CSV}):")
    for k, v in stats.items():
        print(f"{k},{v}")


if __name__ == "__main__":
    main()