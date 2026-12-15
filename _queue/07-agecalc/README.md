<p align="center"><img src="screenshots/preview.png" alt="agecalc demo" width="820"></p>

# agecalc

Exact age in years, months and days, plus the next birthday countdown.

![demo](screenshots/demo.gif)

## Introduction

Age is not just "years since birth": people want the exact years, months and days,
the total number of days lived, and how long until the next birthday. Every
"age calculator" website does this and every one of them gets month-end and
29 February wrong.

`agecalc` handles the calendar properly: month lengths, leap years, and a
29 February birthday in a non-leap year.

Category: **Daily Utilities** &nbsp;|&nbsp; Difficulty: **easy** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- exact age as years, months and days
- total days lived and the weekday you were born on
- days until the next birthday, with the date
- correct month-end arithmetic and 29 February handling
- `--on` to answer the question for any date, not just today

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
cd daily-tools/tools/agecalc
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
agecalc --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py --dob 1995-04-12` | age today |
| `python src/main.py --dob 1995-04-12 --on 2030-01-01` | age on a given date |
| `python src/main.py --dob 2000-02-29` | leap day birthdays handled |

## Command Examples

```bash
python src/main.py --dob 1995-04-12 --on 2026-12-15
```

Exact age, total days, weekday born and the next birthday.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | supported |
| Windows | supported (PowerShell or cmd) |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

****invalid date****

Use ISO format: YYYY-MM-DD. The tool rejects 31 February and similar.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Runs entirely offline. The date never leaves your machine.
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
