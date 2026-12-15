<p align="center"><img src="screenshots/preview.png" alt="urlcheck demo" width="820"></p>

# urlcheck

Check a list of URLs, get status codes and response times, and a non-zero exit when one is down.

![demo](screenshots/demo.gif)

## Introduction

A `for` loop with `curl -s -o /dev/null -w "%{http_code}"` gives you a status but
not the response time, and never a clean exit code. `urlcheck` prints a table and
exits non-zero when something is down, so it drops straight into cron or CI.

It is the smallest useful website status checker: no config file, no daemon, no
dashboard.

Category: **Networking** &nbsp;|&nbsp; Difficulty: **easy** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- status code and response time per URL
- redirects count as up, 4xx and 5xx count as down
- reads a file, one URL per line, with `#` comments
- `--json` for further processing
- exit code 1 when any URL fails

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
cd daily-tools/tools/urlcheck
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
urlcheck --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py https://a.example https://b.example` | check a few URLs |
| `python src/main.py --file urls.txt` | check a list |
| `python src/main.py --file urls.txt --timeout 3` | shorter timeout |
| `python src/main.py --file urls.txt --json` | JSON output |

## Command Examples

```bash
python src/main.py --file urls.txt --timeout 5 || echo 'a site is down'
```

The cron form: only speaks up when something fails.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | supported |
| Windows | supported (PowerShell or cmd) |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

****everything fails with a timeout****

Raise `--timeout`, and check whether the machine needs a proxy. The tool honours HTTPS_PROXY.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Makes a plain HTTPS GET to the URLs you name. Nothing else is contacted.
- No credentials are sent; the User-Agent identifies the tool.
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
