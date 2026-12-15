# Changelog

All notable changes to urlcheck are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## Unreleased

Nothing yet.

## [0.1.0] - 2026-12-15

### Added

- status code and response time per URL
- redirects count as up, 4xx and 5xx count as down
- reads a file, one URL per line, with `#` comments
- `--json` for further processing
- exit code 1 when any URL fails
