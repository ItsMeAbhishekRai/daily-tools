# Changelog

All notable changes to currency are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## Unreleased

Nothing yet.

## [0.1.0] - 2026-12-27

### Added

- Convert `AMOUNT FROM TO` from a local JSON rates file, offline, no API key
- `--all` converts one amount into every currency in the file
- `--list` shows the currencies and rates in the file
- Exact decimal arithmetic, rounded half-up to two decimal places
- Indian digit grouping for INR, thousands elsewhere
- Validates the rates file: codes, duplicate keys, positive finite rates, real dates, 256 KB and 1,000-currency limits
- `--rates -` reads the rates file from stdin; `--json` for scripts
- Exit code 2 for bad arguments or an unusable rates file
