<p align="center"><img src="screenshots/preview.png" alt="datediff demo" width="820"></p>

# datediff

Count days and working days between two dates, skipping weekends and holidays.

![demo](screenshots/demo.gif)

## Introduction

Work out how many days sit between two dates - and how many of those are days
you actually work. Give it a start and an end date and it prints calendar days,
weeks, weekdays, weekend days and working days. Add `--inclusive` to count both
ends, `--weekend fri,sat` for a different work week, and `--holidays FILE` with
your own list of YYYY-MM-DD holidays to subtract them too. `--json` gives the
same numbers in machine-readable form.

Category: **Daily Utilities** &nbsp;|&nbsp; Difficulty: **easy** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- Calendar days, weeks, weekdays, weekend days, holidays and working days in one screen
- `--inclusive` counts both the start and the end date; default leaves the end date out
- `--weekend fri,sat` or `--weekend none` for any work week
- `--holidays FILE` reads YYYY-MM-DD dates, with `#` comments and blank lines ignored
- `--json` for scripts, with every number and the holiday dates that were hit
- Strict YYYY-MM-DD dates and clear errors - bad input exits 2, never guesses
- Bounded work: a 200-year span limit and a 1 MiB holiday-file limit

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
cd daily-tools/_queue/22-datediff
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
datediff --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py 2026-12-01 2026-12-31` | days and working days between two dates |
| `python src/main.py 2026-12-01 2026-12-31 --inclusive` | count both ends |
| `python src/main.py 2026-01-01 2026-01-31 --weekend fri,sat` | a different work week |
| `python src/main.py 2026-12-01 2026-12-31 --holidays holidays.txt` | subtract your holiday list |
| `python src/main.py 2026-12-01 2026-12-31 --holidays holidays.txt --json` | machine-readable output |

## Command Examples

```bash
python src/main.py 2026-12-01 2026-12-31
```

Calendar days, weeks, weekdays, weekend days and working days in one screen.

```bash
python src/main.py 2026-12-01 2026-12-31 --holidays holidays.txt
```

Holidays that fall on a working day are subtracted; a holiday on a Saturday
is not counted twice. The file is one YYYY-MM-DD date per line, `#` comments allowed.

```bash
python src/main.py 2026-12-01 2026-12-31 --weekend fri,sat --json
```

Any work week you like, as JSON for a script.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | not tested |
| Windows | not tested |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

**datediff: not a YYYY-MM-DD start date: '01/12/2026'**

Dates must be ISO format, one four-digit year, month and day separated by dashes.

**datediff: holidays.txt line 3: bad holiday date '2026-02-30' (expected YYYY-MM-DD)**

Fix or remove the line named in the error; the line number is the file's own.

**datediff: end date 2026-11-01 is before start date 2026-12-01**

Swap the two dates - the tool will not silently reorder them.

**datediff: span is ... days; the limit is 73050 days (200 years)**

That range is a typo. Check the years on both dates.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Reads only the holiday file you name, never writes a file and never touches the network
- Holiday files are capped at 1 MiB and 10,000 entries; the date loop is capped at 200 years
- Dates and weekday names are validated strictly - nothing is evaluated or passed to a shell
- The tool never sends your data anywhere unless the description above says it
  talks to the network
- No telemetry, no analytics, no tracking
- This tool needs no credentials: it makes no network calls and reads no API keys

## License

MIT - see [LICENSE](LICENSE).

## Author / Credits

Built by [Abhishek Rai](https://github.com/ItsMeAbhishekRai) as part of
[daily-tools](https://github.com/ItsMeAbhishekRai/daily-tools) - one new tool
every day.

Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md) and
[SECURITY.md](SECURITY.md).
