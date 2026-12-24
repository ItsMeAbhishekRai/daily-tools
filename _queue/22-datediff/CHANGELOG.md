# Changelog

All notable changes to datediff are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## Unreleased

Nothing yet.

## [0.1.0] - 2026-12-16

### Added

- Calendar days, weeks, weekdays, weekend days, holidays and working days in one screen
- `--inclusive` counts both the start and the end date; default leaves the end date out
- `--weekend fri,sat` or `--weekend none` for any work week
- `--holidays FILE` reads YYYY-MM-DD dates, with `#` comments and blank lines ignored
- `--json` for scripts, with every number and the holiday dates that were hit
- Strict YYYY-MM-DD dates and clear errors - bad input exits 2, never guesses
- Bounded work: a 200-year span limit and a 1 MiB holiday-file limit
