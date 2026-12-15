<p align="center"><img src="screenshots/preview.png" alt="datacalc demo" width="820"></p>

# datacalc

Work out how far your daily data allowance actually goes.

![demo](screenshots/demo.gif)

## Introduction

A 1.5 GB per day plan sounds generous until you know that one hour of HD video is
about 1.5 GB. `datacalc` turns a plan into a daily allowance, then turns that
allowance into hours of real activities, so you can plan instead of guessing.

Per-activity figures are the commonly published ones; `--list` shows them and you
can override any of them with `--mb-per-hour`.

Category: **Daily Utilities** &nbsp;|&nbsp; Difficulty: **easy** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- daily allowance from a monthly plan and number of days
- hours available for SD, HD, 4K video, calls, music and downloads
- `--mb-per-hour` to use your own figure
- `--list` shows every activity it knows
- no network: it is arithmetic, not a speed test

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
cd daily-tools/tools/datacalc
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
datacalc --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py --plan 1.5 --days 30` | daily allowance for a 1.5 GB plan |
| `python src/main.py --plan 1.5 --activity hd` | hours of HD video per day |
| `python src/main.py --plan 2 --activity video4k --mb-per-hour 7000` | your own figure |
| `python src/main.py --list` | known activities and their data rates |

## Command Examples

```bash
python src/main.py --plan 1.5 --days 30
```

Daily allowance, then what that buys for each activity.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | supported |
| Windows | supported (PowerShell or cmd) |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

****the hours look too optimistic****

Published rates are averages. Use `--mb-per-hour` with a figure measured on your own connection.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Pure arithmetic, fully offline.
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
