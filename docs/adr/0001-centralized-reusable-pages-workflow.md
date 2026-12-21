# ADR 0001: Centralized Reusable GitHub Pages Workflow

- **Status:** Accepted
- **Date:** 2026-12-21

## Context

`kreier` maintains 101+ public repositories using legacy GitHub Pages (`build_type: legacy`). We want every Pages site to publish a `/api/v1/status.json` endpoint alongside its normal site content. Duplicating build, JSON generation, artifact upload, and deployment logic across 100+ repositories would be hard to maintain and error-prone when updating the schema or action versions.

## Decision

Create a single centralized reusable workflow in `kreier/status-api` at `.github/workflows/legacy-pages-with-status.yml` triggered via `workflow_call`:

- Inputs: `source_path` (string, default `.`) and `use_jekyll` (boolean, default `false`).
- Checks out with `fetch-depth: 0` so commit counts and creation timestamps are accurate.
- Replicates legacy behavior: builds with `actions/jekyll-build-pages@v1` when `use_jekyll: true` (followed by `sudo chown -R "$(id -u):$(id -g)" ./_site` because the Jekyll Docker container writes `_site` as `root`), or copies static files excluding `.git`, `.github`, and `_site` when `use_jekyll: false`.
- Generates `./_site/api/v1/status.json` before `actions/upload-pages-artifact@v3` and deploys with `actions/deploy-pages@v4`.
- Each participating repository only needs a minimal `.github/workflows/pages.yml` caller referencing `kreier/status-api/.github/workflows/legacy-pages-with-status.yml@main` and `build_type: workflow` on GitHub Pages.

## Consequences

- **Positive:** Schema updates, bug fixes, and action version bumps happen in one place (`kreier/status-api@main`) and take effect immediately on the next build of any caller repository.
- **Negative:** Caller repositories depend on `kreier/status-api` remaining public and accessible on `main`.
