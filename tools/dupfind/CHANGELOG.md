# Changelog

All notable changes to dupfind are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## Unreleased

Nothing yet.

## [0.1.0] - 2026-12-15

### Added

- groups by size, then confirms with sha256 - no false positives
- sorted by wasted space, biggest first
- `--min-size` to ignore small files
- `--json` for scripting
- exit code 1 when duplicates exist, so it works as a check
