# Changelog

All notable changes to linuxhealth are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## Unreleased

Nothing yet.

## [0.1.0] - 2026-12-15

### Added

- load average, with a per-CPU figure so you know if work is queuing
- memory and swap with a bar, in one line each
- disk usage for any mount point you name
- the top processes by resident memory
- failed systemd units, skipped cleanly when systemd is absent
- `--json` for scripts and checks
- zero dependencies, works on any Linux with /proc
