# Changelog

All notable changes to logsum are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## Unreleased

Nothing yet.

## [0.1.0] - 2026-12-15

### Added

- Failed logins counted per source address and per username
- Accepted logins listed per account, so a new one stands out
- Flags any address that got in **after** failing - the brute-force signal
- Repeat offenders listed separately, with a `--threshold` you control
- Understands `Failed password`, `Accepted publickey`, `Invalid user`, `maximum authentication attempts exceeded` and `pam_unix` lines
- IPv4 and IPv6, with the address normalised through `ipaddress`
- `--json` for a pipeline, text for a human
- Exit code 1 when something is suspicious, so a cron job can alert on it
- Reads a file lazily, one line at a time, and caps what it tracks
