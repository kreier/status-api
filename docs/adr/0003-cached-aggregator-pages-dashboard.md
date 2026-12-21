# ADR 0003: Cached Aggregator & Interactive GitHub Pages Dashboard

- **Status:** Accepted
- **Date:** 2026-12-21

## Context

An interactive dashboard on `https://kreier.github.io/status-api/` needs to display the status of all GitHub Pages repositories under `kreier`. If the browser fetched 100+ `/api/v1/status.json` endpoints on every page load, it would be slow, noisy in browser dev tools, and cause unnecessary repeated requests across all hosted sites.

## Decision

Separate collection from presentation using a cached JSON file:

1. **Collector script (`scripts/collect_status.py`):** Reads `data/pages_workflows.csv` (filtering `has_pages == true`), concurrently fetches `https://kreier.github.io/<repo>/api/v1/status.json`, and writes a single aggregated snapshot to `docs/data/status_cache.json` (with summary counts, per-repo HTTP status, latency, and full returned payload).
2. **Manual collection workflow (`.github/workflows/collect-status.yml`):** Triggered manually via `workflow_dispatch`, runs `scripts/collect_status.py`, and commits `docs/data/status_cache.json` if changed.
3. **Interactive dashboard (`docs/index.html`):** Deployed via `legacy-pages-with-status.yml` (`source_path: 'docs'`, `use_jekyll: false`), fetches only `./data/status_cache.json` on load, and provides search, filtering, sorting, and links to each repository, live site, workflow run, and raw status endpoint.

## Consequences

- **Positive:** Page loads require a single static JSON fetch, work offline/cached, and never spam 100+ endpoints per visitor.
- **Negative:** Dashboard data reflects the latest `collect-status.yml` run rather than real-time state until the manual workflow is triggered again.
