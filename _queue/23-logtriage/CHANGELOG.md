# Changelog

All notable changes to logtriage are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## Unreleased

Nothing yet.

## [0.1.0] - 2026-12-30

### Added

- Masks timestamps, IPv4 addresses, uuids, hex ids, emails and numbers to build one template per message
- Ranks the templates by count, with each template's share of the log and the line it first appeared on
- Flags **rare** templates (seen at most `--rare-max` times) and **late** templates (first seen in the last `--late-window` percent of a 20+ line log, and still small)
- Shows the real line number and text of up to two examples under every unusual template
- Reads a file or stdin, and streams it: nothing is held in memory but the templates
- Bounded by design: `--max-lines` caps the read and an over-long line is cut before it is masked
- Exit codes that mean something: 0 nothing unusual, 1 unusual templates found, 2 unreadable input
- `--json` for a pipeline, `--top N` to widen or narrow the ranking
- Standard library only - no model, no API key, no network, no subprocess
