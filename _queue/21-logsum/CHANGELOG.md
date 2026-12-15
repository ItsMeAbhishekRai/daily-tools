# Changelog

All notable changes to logsum. Follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [0.1.0] - 2026-12-16

### Added
- Reads an sshd `auth.log` from a file or stdin and streams it line by line.
- Counts failed logins, distinct source addresses and targeted usernames.
- Counts "Invalid user" probes separately, without inventing a source address.
- Reports any address that failed and then logged in, which is the signal that
  usually means someone got in.
- Exit 1 when the log looks probed, 0 when it is quiet, 2 on bad input.
- `--top`, `--threshold` and `--json`.
