# Changelog

All notable changes to phishingurl are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## Unreleased

Nothing yet.

## [0.1.0] - 2026-12-29

### Added

- Scores a URL from 0 to 100 and names the risk band: none, low, medium or high
- Explains every point: each signal is printed with the points it added and why
- Catches userinfo tricks (`paypal.com@evil.ru`), backslashes, percent-encoded hosts and punycode
- Flags IP-address hosts, non-standard ports, deep subdomain chains, hyphen-heavy and long host names
- A brand is only safe on its own domain: `paypal.com.account-verify.tk` is not paypal.com
- Warns on abused TLDs, phishing keywords, long URLs, redirect links and `.exe`/`.zip` downloads
- Never fetches anything: no DNS, no HTTP, no subprocess, no file written
- `--json` for a pipeline, `--from-file` for a list, stdin when piped, `--fail-over N` for CI
- Exit codes that mean something: 0 clean, 1 a URL reached `--fail-over`, 2 bad input
