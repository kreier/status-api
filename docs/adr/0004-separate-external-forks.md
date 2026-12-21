# ADR 0004: Separate External Forks from Summary Totals

- **Status:** Accepted
- **Date:** 2026-12-21

## Context

Among the 160 public GitHub Pages repositories under `kreier`, 18 are forks. Several forks represent active projects or organization repositories (`aisvn-solarpower`, `solardata`, `googletrans-test`, `KLZ`, `reactivate23`, `reset23`), while others are upstream/third-party or archived reference forks (e.g., `force-curves`, `MeshCommander`, `coremark`, `nbench`, `OpenTPU-Benchmark`, `micro-repl`). Counting external forks in the dashboard summary inflates total commit counts, site size, and active endpoint ratios.

## Decision

1. Maintain an explicit, version-controlled list of excluded forks in `data/excluded_forks.txt` (one repository name per line; `#` comments and blank lines allowed).
2. In `scripts/collect_status.py`, keep collecting live status for all Pages repositories, but split `docs/data/status_cache.json` into:
   - `repositories` — owned repositories and active forks included in the summary.
   - `excluded_forks` — repositories listed in `data/excluded_forks.txt`, excluded from `summary` totals (`total_pages_repos`, `active_endpoints`, `missing_or_error`, `total_commits_reported`, `total_size_bytes_reported`). A new `summary.excluded_forks` count tracks how many repositories are in the second list.
3. In `docs/index.html`, render `excluded_forks` in a separate table below the main repository table so they remain visible and inspectable without affecting primary metrics.

## Consequences

- **Positive:** Summary KPIs accurately reflect owned and actively maintained projects while still monitoring forked sites in a separate table.
- **Negative:** Moving a fork between lists requires editing `data/excluded_forks.txt` and refreshing `docs/data/status_cache.json`.
