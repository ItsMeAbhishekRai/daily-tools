# Changelog

All notable changes to sitemap are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## Unreleased

Nothing yet.

## [0.1.0] - 2026-12-16

### Added

- Validates `<urlset>` and `<sitemapindex>` documents, namespaced or not
- Reports every entry with a bad or missing `<loc>`, relative URLs and wrong schemes
- Finds duplicate URLs and tells you which entry came first
- Checks `<lastmod>` against the W3C datetime form, including impossible dates
- Validates `<changefreq>` and `<priority>` against the protocol's allowed values
- Enforces the 50,000-entry and 50 MB limits the protocol sets
- Refuses a document that declares a DTD, so entity expansion cannot run
- Exit codes that mean something: 0 clean, 1 problems found, 2 unreadable input
- `--json` for a pipeline, `--strict` to fail on warnings
