# AGENTS.md

Instructions for AI coding agents working in `kreier/status-api`.

## Repository Purpose

`kreier/status-api` provides:
1. Inventory and audit scripts (`scripts/`) for `kreier`'s GitHub repositories and GitHub Pages configurations.
2. A centralized reusable GitHub Actions workflow (`.github/workflows/legacy-pages-with-status.yml`) that builds/copies GitHub Pages sites and injects `/api/v1/status.json`.
3. A cached status aggregator (`scripts/collect_status.py`, `.github/workflows/collect-status.yml`) and interactive GitHub Pages dashboard (`docs/index.html`).

## Privacy & Security Rules (Strict)

- **Never leak private repositories:** Private repositories may be counted in aggregate totals (`data/statistics.csv`), but their names, URLs, commit counts, or metadata must **never** be written to `data/pages_workflows.csv`, `docs/data/status_cache.json`, logs, or commits.
- **Never commit secrets or tokens:** Rely on `gh` CLI authentication locally and `GITHUB_TOKEN` in GitHub Actions.

## Key Paths

- `.github/workflows/legacy-pages-with-status.yml` — Centralized reusable `workflow_call` workflow.
- `.github/workflows/collect-status.yml` — Manual `workflow_dispatch` workflow to refresh `docs/data/status_cache.json`.
- `.github/workflows/pages.yml` — Deploys `docs/` as GitHub Pages for `status-api` itself.
- `scripts/find_pages_workflows.py` — Audits owned repos via `gh api` and writes `data/pages_workflows.csv` and `data/statistics.csv`.
- `scripts/collect_status.py` — Fetches `/api/v1/status.json` for all Pages-enabled public repos and writes `docs/data/status_cache.json`.
- `scripts/list_private_repositories.py` — Local-only helper to list private repos to stdout (never write output to tracked files).
- `docs/index.html` — Interactive status dashboard reading `./data/status_cache.json`.
- `docs/adr/` — Architecture Decision Records documenting design choices.

## Conventions

- **Architecture Decision Records:** Document significant architectural or schema changes in `docs/adr/NNNN-title.md` before or alongside implementation.
- **JSON Schema:** Keep all timestamps in UTC ISO 8601 (`YYYY-MM-DDTHH:MM:SSZ`), numeric stats as raw JSON integers, and missing `version` tags as `null`.
- **Line Endings:** `.sh` and `.csv` files use LF line endings (`.gitattributes`).
- **Verification:** Before reporting workflow or script changes as complete, run the script locally (or trigger `workflow_dispatch` on test repositories) and verify live outputs.
