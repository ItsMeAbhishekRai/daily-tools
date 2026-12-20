# Changelog

All notable changes to headers are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## Unreleased

Nothing yet.

## [0.1.0] - 2026-12-20

### Added

- Scores eleven header rules out of 100, with a letter grade
- Explains every point lost, in the report and in `--json`
- Reads the CSP itself: `unsafe-inline`, `unsafe-eval`, `*`, `data:`, missing `object-src`, report-only
- Checks HSTS max-age against the 180-day minimum, `includeSubDomains` and `preload`
- Audits every `Set-Cookie` for `Secure`, `HttpOnly` and `SameSite` - names only, never values
- Detects version banners: `Server`, `X-Powered-By`, `X-AspNet-Version`, `X-Generator`
- Fetches headers only, never the body; follows redirects to http(s) only, bounded
- Audits a saved header block from a file or stdin, with no network at all
- `--fail-under` turns the score into a CI gate; `--json` feeds a dashboard
- Standard library only, no dependencies, no telemetry
