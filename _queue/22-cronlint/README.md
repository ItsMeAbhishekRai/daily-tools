<p align="center"><img src="screenshots/preview.png" alt="cronlint demo" width="820"></p>

# cronlint

Check a crontab before you install it: syntax, plain-English meaning, next run times.

![demo](screenshots/demo.gif)

## Introduction

`cronlint` reads a crontab the way cron itself would, before you install it. Every
field is checked, every line is explained in one sentence of plain English, and the
next few run times are computed - so the two classic cron failures are caught
first: a job that never fires at all, and a job that fires at a time you did not
mean.

It never runs the commands it reads, never edits a crontab, and never talks to the
network. It parses text and prints what cron would do with it.

Category: **Linux Tools** &nbsp;|&nbsp; Difficulty: **medium** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- Validates all five fields: `*`, lists, ranges, steps, `JAN`/`MON` names, and 7 as Sunday
- Explains each line in plain English: `at 02:30, every day`, `at minutes 0, 15, 30, 45 past hours 9-17, on Mon-Fri`
- Computes the next run times from a reference instant you choose, so the output is reproducible
- Catches schedules that can never fire, like 31 February, before the job silently does nothing
- Warns when day-of-month and day-of-week are both set, because cron ORs them rather than ANDs
- Warns about an un-escaped `%` in a command, which cron turns into a newline
- Understands `@daily`, `@hourly`, `@weekly`, `@monthly`, `@yearly`, `@midnight` and `@reboot`
- Flags duplicate lines and pointless steps like `*/1`
- `--user-column` for `/etc/crontab` style files, `--json` for scripting, `--quiet` for problems only
- Exit code 1 when anything is wrong, so it drops straight into CI or a pre-deploy hook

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
cd daily-tools/_queue/22-cronlint
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
cronlint --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py crontab.txt` | check a file: every line, its meaning and its next runs |
| `cat /etc/crontab | python src/main.py` | read from stdin instead of a file |
| `python src/main.py crontab.txt --quiet` | only the lines with a warning or an error |
| `python src/main.py crontab.txt --at 2026-12-17T09:36` | pin the reference time, so the output never drifts |
| `python src/main.py crontab.txt --next 5` | show five upcoming runs per line |
| `python src/main.py /etc/crontab --user-column` | the 6th field is the user, as in the system crontab |
| `python src/main.py crontab.txt --json` | machine-readable output for a script |

## Command Examples

```bash
python src/main.py crontab.txt --at 2026-12-17T09:36
```

The full report. Each line gets its raw text, a one-sentence meaning, any warning, and the next two run times. The summary counts ok, warning and error lines, and the exit code is 1 if any line has a problem.

```bash
python src/main.py crontab.txt --quiet
```

Only the lines that need attention - the shape you want in a CI step or a pre-deploy check.

```bash
python src/main.py /etc/crontab --user-column
```

System crontabs have a user column between the schedule and the command. Without `--user-column` that column is read as the start of the command.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | not tested |
| Windows | not tested |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

**`error: expected 5 time fields and a command, found 4 field(s)`**

A cron line is five time fields and then the command. If the schedule looks right, check that the command is on the same line - cron does not continue onto the next line.

**`error: this schedule never runs`**

The date part can never come true, for example day 31 in February. cron accepts the line silently and the job never runs, which is why this is an error here.

**`warning: day-of-month and day-of-week are both set`**

This is valid cron, but it means OR: the job runs on the 1st **and** on every Monday. If you meant the first Monday of the month, put the condition inside the command instead.

**The next runs look wrong by a few hours**

cron uses the timezone of the machine, and `--at` is interpreted in your local timezone. Pass a full ISO 8601 instant with an offset to be explicit.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- The tool never executes a command it reads - it parses text and prints a report
- It never writes to a crontab or to any other file; output goes to stdout only
- Input is capped at 1 MiB and must be a regular file, so a fifo or a device cannot hang it
- No network access, no telemetry, no credentials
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
