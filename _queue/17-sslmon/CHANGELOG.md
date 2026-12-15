# Changelog

All notable changes to sslmon are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## Unreleased

Nothing yet.

## [0.1.0] - 2026-12-15

### Added

- subject, issuer and validity dates
- days until expiry, with a configurable warning threshold
- the DNS names the certificate covers
- exit code 1 when expired or inside the warning window
- `--json` for monitoring systems
