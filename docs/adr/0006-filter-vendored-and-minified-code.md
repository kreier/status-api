# ADR 0006: Filter Vendored Libraries, Minified Bundles, and Imported Data

- **Status:** Accepted
- **Date:** 2026-12-23

## Context

Auditing the aggregated `languages` stats across 207 repositories revealed several outliers where third-party libraries, minified bundles, or imported reference corpora dominated the metrics:

- **`tripitaka`**: `3,941` imported `.xhtml` scripture files (`19 MB`) and a `1.5 MB` single-line CSS file.
- **`swagger`**: `4.0 MB` of `swagger-ui*.js` in `30` lines (`136 KB/line`) and `177 KB` of `swagger-ui.css` in `16` lines.
- **`click-classifier`**: `p5js/0.12.2/p5.js` (`3.98 MB`, `106,858 LOC`), `ml5.min.js`, and `p5.sound.min.js`.
- **`solar`**: `docs/esptool.bundle.js` (`308 KB` in `2` lines).
- **`obsidian`**: Third-party plugin bundles under `.obsidian/plugins/` (`dataview/main.js`, `1.3 MB`).
- **`review1`**: Generated `posters/poster_*.html` (`2.3 MB` total, `~2.8 KB/line`).

## Decision

Apply a 3-layer filter inside `compute_top_languages()` (in both `.github/workflows/legacy-pages-with-status.yml` and `.github/actions/generate-status/action.yml`):

1. **Path & filename heuristics:**
   - Exclude vendored/plugin/build directories: `vendor/`, `vendored/`, `third_party/`, `third-party/`, `node_modules/`, `.obsidian/plugins/`, `bower_components/`, `external/`.
   - Exclude common minified/vendored library filenames: `*.min.js`, `*.min.css`, `*.bundle.js`, `*.bundle.css`, `*-bundle.js`, `*-bundle-core.js`, `swagger-ui*`, `p5.js`, `p5.sound.js`, `ml5.js`, `jquery*.js`, `bootstrap*.js`, `bootstrap*.css`, `three.js`, `d3.js`, `chart.js`, `plotly*.js`, `katex*.js`, `katex*.css`, `mathjax*.js`.
   - Remove `.xhtml` from `ext_map` (typically imported ebook/corpus reference data rather than handwritten web UI).
2. **Minified / embedded content heuristic:**
   - For `.js`, `.css`, and `.html` files larger than `10 KB`, skip files where `bytes / non_empty_lines > 500`.
3. **`.gitattributes` support (GitHub Linguist compatible):**
   - If a repository contains a root `.gitattributes` file, honor glob patterns tagged with `linguist-vendored` or `linguist-generated` (when not set to `=false`).

## Consequences

- **Positive:** Dramatically more accurate language metrics without requiring manual edits in every repository, while giving individual repos standard `.gitattributes` opt-out control compatible with GitHub Linguist.
- **Negative:** Existing cached entries refresh gradually as repositories rebuild (or via targeted reruns for the 6 affected outliers).
