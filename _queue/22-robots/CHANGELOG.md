# Changelog

All notable changes to robots are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## Unreleased

Nothing yet.

## [0.1.0] - 2026-12-19

### Added

- Parses `User-agent`, `Allow`, `Disallow`, `Crawl-delay` and `Sitemap` per RFC 9309, including `*` and `$` patterns and group merging
- Answers "is this path allowed for this crawler" with the exact rule and line number that decided it
- Finds the mistakes that break crawling: a `Disallow: /` that closes the site, rules before any `User-agent`, duplicate rules, patterns that can never match, unknown directives, a missing `Sitemap:`
- Accepts a path, a bare path or a full URL to test, and normalises all three
- `--json` for CI, and `--fail-on` to choose which finding severity fails the build
- Reads stdin, so `curl -s https://example.com/robots.txt | robots -` works without the tool touching the network
- No network calls, no dependencies, nothing written to disk
