# status-api

![GitHub License](https://img.shields.io/github/license/kreier/status-api)
![GitHub Release](https://img.shields.io/github/v/release/kreier/status-api)

Utilities, inventory data, and schema documentation for exposing static JSON status endpoints (`/api/v1/status.json`) across `kreier.github.io` GitHub Pages repositories.

## Repository Structure

```text
status-api/
├── scripts/
│   └── find_pages_workflows.sh   # Audits Pages-enabled repos and deployment workflows
├── data/
│   └── pages_workflows.csv       # Generated inventory of GitHub Pages configurations
├── .gitattributes                # Enforces LF line endings for .sh and .csv
└── README.md
```

## Auditing GitHub Pages Workflows

`scripts/find_pages_workflows.sh` uses the GitHub CLI (`gh`) and REST API to find public repositories under `kreier` with GitHub Pages enabled (`has_pages == true`), inspect their build configuration, and identify any workflow files in `.github/workflows/` that deploy to Pages.

### Usage

Ensure `gh` is authenticated, then run from the repository root:

```bash
chmod +x scripts/find_pages_workflows.sh
./scripts/find_pages_workflows.sh > data/pages_workflows.csv
```

### CSV Columns (`data/pages_workflows.csv`)

| Column | Description |
| :--- | :--- |
| `repo` | Repository name under `kreier`. |
| `build_type` | GitHub Pages build mode (`workflow`, `legacy`, or `unknown`). |
| `source_branch_or_path` | Configured branch and optional folder for `legacy` builds (e.g., `main:/docs`, `gh-pages:/`). Empty for `workflow` builds. |
| `pages_workflows` | Semicolon-separated list of `.yml`/`.yaml` filenames referencing Pages deployment actions (`actions/deploy-pages`, `upload-pages-artifact`, `peaceiris/actions-gh-pages`, `github-pages-deploy-action`, or `gh-pages`), or `none`. |
| `archived` | Whether the public GitHub repository is archived (`true` or `false`). |
| `fork` | Whether the public GitHub repository is a fork (`true` or `false`). |
| `license` | SPDX license identifier from the GitHub API (e.g., `MIT`, `Apache-2.0`), or empty if none. |

## Static Status Endpoint Schema (`/api/v1/status.json`)

Each participating repository generates a lowercase `api/v1/status.json` file during its existing GitHub Actions build step (right before `actions/upload-pages-artifact`). Once deployed, it is reachable at:

`[https://kreier.github.io/](https://kreier.github.io/)<repo>/api/v1/status.json`

### Example Payload (`v1`)

```json
{
  "schema_version": 1,
  "project": "timeline",
  "status": "ok",
  "last_built": "2026-12-21T00:00:00Z",
  "commit_sha": "a1b2c3d",
  "commit_count": 142,
  "stats": {
    "total_size_bytes": 4829100,
    "file_count": 142
  }
}
```

### Field Reference

| Field | Type | Description |
| :--- | :--- | :--- |
| `schema_version` | integer | Schema version identifier (`1`). |
| `project` | string | Repository name. |
| `status` | string | Build/site status indicator (e.g., `"ok"`). |
| `last_built` | string | UTC ISO 8601 timestamp of the Pages build. |
| `commit_sha` | string | Git commit SHA that triggered the build. |
| `commit_count` | integer | Total commit count (`fetch-depth: 0` required on checkout). |
| `stats.total_size_bytes` | integer | Total size of the published site directory in bytes. |
| `stats.file_count` | integer | Total number of files in the published site directory. |

## Archived Repositories

When a repository is archived on GitHub it becomes read-only, so GitHub Actions can no longer rebuild `/api/v1/status.json`. The existing GitHub Pages site and its last deployed `status.json` remain live.

- `scripts/find_pages_workflows.py` records `archived` (`true`/`false`) per public repository in `data/pages_workflows.csv` and counts public Pages-enabled archived repositories in `data/statistics.csv` (`pages_archived`).
- `scripts/collect_status.py` copies `archived` onto each entry in `docs/data/status_cache.json` (also honoring an optional `"archived": true` field inside a site's `status.json` if present) and reports `summary.archived_repos`.
- `docs/index.html` displays an `archived` badge in the Overview, Build Details, and External Forks tables and adds `Archived` / `Non-archived` status filter options.

See [ADR 0007: Support for Archived Repositories](docs/adr/0007-archived-repositories.md) for the full design and archiving checklist.

## Dashboard Diagrams

The dashboard (`docs/index.html`) includes a **Diagrams** tab with interactive SVG donut charts (filtered by the search, status, and build controls) showing:

- **Releases / Versions** (`No release`, `< 1 (0.x)`, `1.x`, `2.x`, `3.x+`, `Year / date tag`, `Other tag`)
- **Licenses** (SPDX IDs sourced from the GitHub REST API via `data/pages_workflows.csv`)
- **Commits** (`1–5`, `6–10`, `11–25`, `26–50`, `51–100`, `101+`)
- **Forked Status** (`Original`, `Active fork (main list)`, `External fork (excluded)`)

None of these require updating individual repositories or un-archiving archived ones. See [ADR 0008](docs/adr/0008-metadata-enrichment-and-diagrams.md).

### Checklist Before Archiving a Repository

1. Tag and publish any final release on the repository.
2. Trigger/wait for a final GitHub Pages build so `/api/v1/status.json` captures the final `version` and metadata.
3. Archive the repository on GitHub (Settings → Archive this repository, or `gh repo archive kreier/<repo>`).
4. Refresh `data/pages_workflows.csv` (`python3 scripts/find_pages_workflows.py`) and `docs/data/status_cache.json` (`python3 scripts/collect_status.py`).
