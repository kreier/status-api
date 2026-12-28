# ADR 0008: Repository Metadata Enrichment (`fork`, `license`) and Diagrams Tab

- **Status:** Accepted
- **Date:** 2026-12-28

## Context

To visualize portfolio-wide distributions across `kreier.github.io` repositories — releases/versions, licenses, commit counts, and forked status — the dashboard needs license and fork metadata alongside the existing `/api/v1/status.json` metrics. Because archived repositories (such as `vex2022`, `Wificar23`, and `T80`) are read-only on GitHub, adding these fields inside each repository's workflow would require un-archiving and rebuilding them.

## Decision

1. **Source `license` and `fork` from the GitHub REST API (no per-repo changes required):**
   - `scripts/find_pages_workflows.py` records `fork` (`true`/`false`) and `license` (SPDX ID from `license.spdx_id`, or empty string) for public repositories in `data/pages_workflows.csv`, alongside `archived` (ADR 0007).
   - `data/statistics.csv` adds `pages_forks` (count of public Pages-enabled forks) alongside `pages_archived`.
   - `scripts/collect_status.py` copies `fork` and `license` (`null` when absent) onto every entry in `docs/data/status_cache.json`.
   - Release/version ranges and commit counts continue to come from each site's `data.version` and `data.commit_count` fields.

2. **Add a `Diagrams` tab in `docs/index.html`:**
   - Reuse the Languages tab's SVG donut-chart card pattern across a responsive 2×2 grid that reacts to the active search, status, and build filters:
     - **Releases / Versions:** `No release`, `< 1 (0.x)`, `1.x`, `2.x`, `3.x+`, `Year / date tag`, `Other tag`.
     - **Licenses:** SPDX license IDs (`MIT`, `Apache-2.0`, etc.).
     - **Commits:** `1–5`, `6–10`, `11–25`, `26–50`, `51–100`, `101+`.
     - **Forked Status:** `Original`, `Active fork (main list)`, `External fork (excluded)`.

## Consequences

- **Positive:** Zero un-archiving or per-repo workflow changes needed; full portfolio visibility directly inside the dashboard; consistent styling with the existing Languages chart.
- **Negative:** Like `archived` (ADR 0007), `fork` and `license` refresh when `data/pages_workflows.csv` is updated from the GitHub API rather than on standalone `collect-status.yml` runs.
