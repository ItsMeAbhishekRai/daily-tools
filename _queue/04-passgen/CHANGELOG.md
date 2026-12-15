# Changelog

All notable changes to passgen are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## Unreleased

Nothing yet.

## [0.1.0] - 2026-12-15

### Added

- passwords with a guaranteed mix of lower, upper, digit and symbol
- look-alike characters (I l 1 O 0 o) removed by default
- passphrase mode from a built-in word list
- entropy in bits with a plain verdict: weak, ok, strong, very strong
- `--no-entropy` for scripting, `--count N` for batches
