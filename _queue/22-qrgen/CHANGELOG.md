# Changelog

All notable changes to qrgen are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## Unreleased

Nothing yet.

## [0.1.0] - 2026-12-18

### Added

- versions 1-40 and error correction levels L, M, Q and H
- numeric, alphanumeric and byte (UTF-8) modes, chosen automatically for the
  smallest code
- terminal output in Unicode half blocks, or `##` with `--ascii`
- PNG output with `--output`, any scale, and the standard 4-module quiet zone
- automatic mask selection using the standard's four penalty rules
- `--json` for scripts, `--mode` and `--mask` when you need to force a choice
- a summary line: version, level, mask, mode and module count
- no dependencies, no network, no API key
