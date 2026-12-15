# Changelog

All notable changes to renamer are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## Unreleased

Nothing yet.

## [0.1.0] - 2026-12-15

### Added

- dry-run by default, with the full old to new mapping printed
- refuses a target that already exists, and refuses duplicate targets
- two-phase rename, so `a -> b` and `b -> a` both work
- `--undo-file` records the reverse mapping
- filter by extension, start the counter anywhere
