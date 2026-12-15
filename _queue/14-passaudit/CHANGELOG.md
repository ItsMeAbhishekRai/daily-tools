# Changelog

All notable changes to passaudit are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## Unreleased

Nothing yet.

## [0.1.0] - 2026-12-15

### Added

- score 0 to 4 with a plain verdict: very weak to very strong
- explains every point lost, and what to change
- entropy in bits, computed from the character set actually used
- detects common passwords, keyboard runs, alphabet runs and repeats
- reads from stdin with `--stdin`, so the password stays out of shell history
- exit code 1 for a weak password, so it works as a check
