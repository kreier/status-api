# ADR 0005: Top 3 Languages in `status.json` & Tabbed Dashboard (`v1.1.0`)

- **Status:** Accepted
- **Date:** 2026-12-21

## Context

With 207 GitHub Pages repositories live (`195` main + `12` excluded forks) and `30` skipped forks, the single-page dashboard had grown cramped and required horizontal scrolling. Users also wanted:
- A category/view selector at the top to switch between compact views without hiding `Last Built` permanently.
- Top 3 programming/markup languages per repository (LOC, percent, and KB of source code files).
- Sortable headers on the External Forks table and clean word wrapping on the Skipped Forks table.
- A visible release version (`v1.1.0`).

## Decision

1. **Additive `languages` array in `/api/v1/status.json` (`schema_version: 1`):**
   - Both `.github/workflows/legacy-pages-with-status.yml` and `.github/actions/generate-status/action.yml` scan Git-tracked source files (`git ls-files`) inside the repository checkout (ignoring binaries, lockfiles, images, and generated build outputs).
   - Map known code/markup extensions to language names and aggregate non-empty lines (`loc`) and size (`bytes`).
   - Emit the top 3 languages sorted by bytes descending:
     ```json
     "languages": [
       { "name": "Python", "loc": 420, "bytes": 14800, "kb": 14.5, "percent": 62.3 }
     ]
     ```
   - Remains backwards-compatible: repositories that have not yet re-run their workflow simply omit `languages` (shown as `—` until rebuilt).

2. **Dashboard `v1.1.0` (`docs/index.html`):**
   - Widen container from `1280px` to `1520px`.
   - Add top category tabs: **Overview** (default, omits `Last Built` to eliminate horizontal scrolling), **Languages**, **Build Details** (includes `Last Built`, `Created`, `Largest File`, `Branch:Path`, `SHA`), **External Forks** (sortable like the main table), and **Skipped Forks** (word-wrapped text cells).
   - Display release badge `v1.1.0` in the header linking to the GitHub Release.

## Consequences

- **Positive:** Zero horizontal scrolling in Overview on laptop screens, sortable External Forks, clean wrapping on Skipped Forks, and language statistics produced centrally on the next build of every repo.
- **Negative:** Existing repositories populate `languages` gradually as they rebuild (or after a batch re-run).

## Revision (`v1.1.1` — 2026-12-21)

- Excluded data, config, and prose extensions (`.json`, `.yml`, `.yaml`, `.toml`, `.xml`, `.md`, `.markdown`, `.mdx`) from `compute_top_languages()` so cached JSON datasets and docs don't drown out real source code (matching GitHub Linguist's convention).
- **API versioning policy:** All backwards-compatible / additive changes remain on `/api/v1/status.json` (`"schema_version": 1`). Only breaking changes (removing/renaming fields or changing types) will introduce `/api/v2/status.json` (`"schema_version": 2`).
