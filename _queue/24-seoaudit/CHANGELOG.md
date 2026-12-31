# Changelog

All notable changes to seoaudit are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## Unreleased

Nothing yet.

## [0.1.0] - 2026-12-31

### Added

- Checks the title, meta description, `<h1>`, heading order, alt text, viewport, charset and canonical
- Reads a URL, a local HTML file or stdin (`-`)
- One request only: links on the page are counted, never followed
- Refuses non-http(s) URLs and redirects to any other scheme
- Bounded by `--max-bytes` and `--timeout`, with the byte limit enforced while reading
- Exit codes that mean something: 0 clean, 1 problems found, 2 unreadable input
- `--json` for a pipeline, `--strict` to fail on warnings as well as errors
