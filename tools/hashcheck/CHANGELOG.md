# Changelog

All notable changes to hashcheck are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## Unreleased

Nothing yet.

## [0.1.0] - 2026-12-15

### Added

- create a manifest from any set of files
- verify a manifest and get a reason per file: ok, missing, unreadable, mismatch
- mismatches print the expected and the actual hash
- `--quiet` for cron jobs that only want to hear about problems
- exit code 1 when anything fails, so it drops into CI
