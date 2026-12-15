<p align="center"><img src="screenshots/preview.png" alt="logsum demo" width="820"></p>

# logsum

What does your auth.log say about break-in attempts?

![demo](screenshots/demo.gif)

## Introduction

Summarise an sshd auth.log: failed logins, the addresses behind them, the usernames being tried, and any login that succeeded from an address that had already failed.

Category: **Cyber Security** &nbsp;|&nbsp; Difficulty: **medium** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- streams the log, so a 2 GB auth.log is fine
- counts failed attempts, source addresses and targeted usernames
- flags an address that failed and then succeeded
- exit 1 when the log looks like it was probed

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
cd daily-tools/_queue/21-logsum
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
logsum --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py /var/log/auth.log` | summarise a log file |
| `journalctl -u ssh --no-pager | python src/main.py` | summarise a pipe |

## Command Examples

```bash
python src/main.py --help
```

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | not tested |
| Windows | not tested |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting


**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Reads only the file or pipe you give it, and writes nothing.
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
