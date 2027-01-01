# Changelog

All notable changes to aierror are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## Unreleased

Nothing yet.

## [0.1.0] - 2027-01-01

### Added

- reads a Python traceback, a Node/browser JavaScript stack trace or a Java
  stack trace, from a file or stdin
- finds the innermost frame in your own code, skipping the standard library,
  `site-packages`, `node_modules` and `java.*`
- plain-language meaning, likely causes and what to try, from a built-in table
  of common errors - no model, no network, no API key
- chained exceptions: Python "during handling" chains and Java `Caused by:` blocks
- `--json` report and `--all` frames flag
- input is read through a 2 MiB cap and long fields are trimmed
- exit code 1 when no stack trace is found, 2 for bad arguments or an unreadable file
