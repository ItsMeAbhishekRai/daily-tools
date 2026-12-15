<p align="center"><img src="screenshots/preview.png" alt="sitehealth demo" width="820"></p>

# sitehealth

Status, redirect, response time and certificate health for a URL, in one screen.

![demo](screenshots/demo.gif)

## Introduction

"Is the site up?" is really four questions: what status came back, did it
redirect, how slow was it, and is the certificate still valid. `sitehealth`
answers all four in one screen and exits non-zero when anything is wrong, so the
same command works in a terminal and in cron.

A broken certificate is reported as a finding, not a crash.

Category: **Networking** &nbsp;|&nbsp; Difficulty: **medium** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- status code and response time
- final URL after redirects
- server header, so you can see what is answering
- certificate days left and issuer for https
- one verdict line, and exit code 1 when the site is down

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
cd daily-tools/tools/sitehealth
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
sitehealth --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py https://example.com` | the full check |
| `python src/main.py https://example.com -t 5` | shorter timeout |
| `python src/main.py https://example.com -w 30 --json` | JSON, warn at 30 days |

## Command Examples

```bash
python src/main.py https://github.com
```

A healthy site: status, time, server and certificate.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | supported |
| Windows | supported (PowerShell or cmd) |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

****TLS error on a site that loads in the browser****

The browser may be accepting a chain the standard library rejects. Check the certificate chain on the server.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Makes one GET to the URL you give it, and reads its certificate. Nothing else is contacted.
- No credentials are sent.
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
