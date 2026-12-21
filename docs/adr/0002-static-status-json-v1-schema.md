# ADR 0002: Static `/api/v1/status.json` Schema (v1)

- **Status:** Accepted
- **Date:** 2026-12-21

## Context

GitHub Pages is a static hosting platform. Calling the GitHub REST API from a browser dashboard for 100+ repositories hits unauthenticated rate limits quickly and exposes no build-output metrics (like rendered site size or HTML/image counts). Each site needs a lightweight, CORS-friendly, static JSON endpoint at `/api/v1/status.json`.

## Decision

Standardize on `schema_version: 1` at `https://kreier.github.io/<repo>/api/v1/status.json` with:

- Identity & build metadata: `schema_version`, `project`, `status`, `build_type` (`"jekyll"` or `"static"`), `branch`, `source_path`, `repo_url`, `run_id`, `run_url`.
- Git & build timestamps (all UTC ISO 8601 `YYYY-MM-DDTHH:MM:SSZ`): `created_at` (first commit on `HEAD`), `last_commit` (latest commit on `HEAD`), `last_built`.
- Versioning: `commit_sha`, `commit_count` (integer), `version` (latest Git tag via `git describe --tags --abbrev=0`, or `null`).
- Site output `stats` (all raw integers): `total_size_bytes`, `file_count`, `html_count`, `image_count`, `largest_file_bytes`.

Note: `created_at` uses `git log --reverse --format=%ct HEAD` (taking the first line) rather than `git log --reverse -n 1`, because Git applies `-n 1` before `--reverse`.

## Consequences

- **Positive:** Every site is self-describing, rate-limit-free, and exposes both Git history and rendered site metrics in a uniform JSON contract.
- **Negative:** Adding or changing fields requires updating `legacy-pages-with-status.yml` and re-running caller workflows for existing sites to pick up the new fields.
