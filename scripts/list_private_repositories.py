#!/usr/bin/env python3
import json
import subprocess


def gh_api_paginated(endpoint: str) -> list[dict]:
    res = subprocess.run(
        ["gh", "api", endpoint, "--paginate"],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(f"gh api failed: {res.stderr.strip()}")

    items = []
    decoder = json.JSONDecoder()
    idx = 0
    raw = res.stdout
    while idx < len(raw):
        while idx < len(raw) and raw[idx].isspace():
            idx += 1
        if idx >= len(raw):
            break
        chunk, idx = decoder.raw_decode(raw, idx)
        items.extend(chunk)
    return items


def main() -> None:
    print("Fetching owned repositories from GitHub API...", flush=True)
    repos = gh_api_paginated("user/repos?affiliation=owner&per_page=100")

    private_repos = sorted(
        (r for r in repos if r.get("private")),
        key=lambda r: r["name"].lower(),
    )

    print(f"\nFound {len(private_repos)} private repositories:\n")
    for i, r in enumerate(private_repos, start=1):
        name = r["name"]
        created = r.get("created_at", "")[:10]
        pushed = r.get("pushed_at", "")[:10]
        archived = " [archived]" if r.get("archived") else ""
        print(f"{i:3d}. {name:<35} created: {created}  last push: {pushed}{archived}")


if __name__ == "__main__":
    main()