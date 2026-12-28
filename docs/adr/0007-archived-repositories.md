# ADR 0007: Support for Archived Repositories

- **Status:** Accepted
- **Date:** 2026-12-28

## Context

Some public GitHub Pages repositories (starting with `kreier/vex2022`) reach completion and should be archived on GitHub. When a repository is archived:

- GitHub makes the repository read-only, so GitHub Actions workflows can no longer run to regenerate `/api/v1/status.json`.
- GitHub Pages keeps serving the last deployed site and its last `/api/v1/status.json` snapshot.
- Changing the reusable workflow alone cannot mark an already-archived repository as archived without unarchiving it first.

Users need a way to identify archived repositories in the inventory, in `docs/data/status_cache.json`, and in the Overview dashboard without breaking existing `schema_version: 1` endpoints.

## Decision

1. **Track `archived` in inventory and cache (source of truth):**
   - `scripts/find_pages_workflows.py` adds an `archived` column (`true`/`false`) to `data/pages_workflows.csv` (from the GitHub REST API `archived` field on public repositories only; private repositories remain counted only in aggregate totals).
   - `scripts/find_pages_workflows.py` adds `pages_archived` to `data/statistics.csv` (count of public Pages-enabled archived repositories).
   - `scripts/collect_status.py` reads `archived` from `data/pages_workflows.csv` (defaulting to `false` if the column is absent) and writes `"archived": true|false` on each repository entry in `docs/data/status_cache.json`. It also supports an optional `"archived": true` field inside a site's `/api/v1/status.json` if present (entry is marked archived if either source reports `true`).
   - `docs/data/status_cache.json` includes `summary.archived_repos` counting archived repositories in the main `repositories` list.
   - Archived repositories remain in `repositories` and continue to be counted in `total_pages_repos` and `active_endpoints` because their Pages sites remain live.

2. **Dashboard Overview (`docs/index.html`):**
   - Render a subtle `archived` badge next to archived repository names in the Overview, Build Details, and External Forks tables.
   - Add `Archived` and `Non-archived` options to the status filter dropdown.

3. **Archiving workflow (recommended sequence):**
   1. Tag and publish any final release on the repository.
   2. Ensure one final GitHub Pages workflow run completes so `/api/v1/status.json` reflects the final `version` and build metadata.
   3. Archive the repository on GitHub (Settings -> Archive this repository, or `gh repo archive kreier/<repo>`).
   4. Refresh `data/pages_workflows.csv` via `scripts/find_pages_workflows.py` (or update that row's `archived` value to `true`) and refresh `docs/data/status_cache.json` via `scripts/collect_status.py`.

## Consequences

- **Positive:** Works for any archived repository with zero commits required after archiving; backwards-compatible with `schema_version: 1`; archived sites stay visible and filterable in the dashboard.
- **Negative:** Archiving status updates on the next inventory refresh rather than automatically on every `collect-status.yml` run (unless that run also queries the GitHub API).
