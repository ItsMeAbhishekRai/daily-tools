<p align="center"><img src="screenshots/preview.png" alt="sslmon demo" width="820"></p>

# sslmon

Certificate expiry, issuer and names for a host, with a warning threshold.

![demo](screenshots/demo.gif)

## Introduction

A certificate that expires on a Sunday takes a site down on a Sunday. `sslmon`
connects, reads the certificate, and tells you who issued it, which names it
covers and how many days are left - and exits non-zero when that number crosses
your threshold, so a cron job can warn you first.

It uses the standard library's TLS stack, so it also fails the same way your
browser would when a chain is broken.

Category: **Cyber Security** &nbsp;|&nbsp; Difficulty: **medium** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- subject, issuer and validity dates
- days until expiry, with a configurable warning threshold
- the DNS names the certificate covers
- exit code 1 when expired or inside the warning window
- `--json` for monitoring systems

## Screenshots / Demo

`screenshots/demo.gif` is a recording of the real thing: the commands in
`meta.json` are executed, their output captured, and the result played back frame
by frame. If the tool breaks, the demo breaks with it.

The still above is the final frame, saved as `screenshots/preview.png`.

## System Requirements

- Python 3.10 or newer
- No external dependencies - standard library only
- No root or sudo needed

## Installation

```bash
git clone https://github.com/ItsMeAbhishekRai/daily-tools.git
cd daily-tools/tools/sslmon
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
sslmon --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py github.com` | check a host |
| `python src/main.py example.com -w 30` | warn at 30 days instead of 14 |
| `python src/main.py example.com -p 8443` | another port |
| `python src/main.py --file cert.pem` | read a saved certificate instead of connecting |

## Command Examples

```bash
python src/main.py github.com
```

Issuer, validity window and days left, with a status line.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | supported |
| Windows | supported (PowerShell or cmd) |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

****certificate verify failed****

The chain is broken or the host serves a self-signed certificate. That is a real finding, not a tool error.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Only reads the certificate the host presents; no scanning, no other ports.
- Uses certificate verification, so a broken chain is reported rather than ignored.
- The tool never sends your data anywhere unless the description above says it
  talks to the network
- No telemetry, no analytics, no tracking
- No secrets are stored; API keys, if any, are read from the environment

## License

MIT - see [LICENSE](LICENSE).

## Author / Credits

Built by [Abhishek Rai](https://github.com/ItsMeAbhishekRai) as part of
[daily-tools](https://github.com/ItsMeAbhishekRai/daily-tools) - one new tool
every day.

Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md) and
[SECURITY.md](SECURITY.md).
