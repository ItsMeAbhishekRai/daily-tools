<p align="center"><img src="screenshots/preview.png" alt="linuxhealth demo" width="820"></p>

# linuxhealth

One screen, one command: is this Linux box healthy or not?

![demo](screenshots/demo.gif)

## Introduction

`linuxhealth` reads `/proc` directly and prints load average, memory, swap, disk
usage, the hungriest processes and any failed systemd units. No dependencies, no
agent, no daemon, no root needed.

`top`, `free` and `df` each answer one question. When a box feels slow you want
all of them at once, plus the one thing nobody remembers to check: failed
services. This is that single command, and it prints JSON when you need it in a
script.

Category: **Linux Tools** &nbsp;|&nbsp; Difficulty: **medium** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- load average, with a per-CPU figure so you know if work is queuing
- memory and swap with a bar, in one line each
- disk usage for any mount point you name
- the top processes by resident memory
- failed systemd units, skipped cleanly when systemd is absent
- `--json` for scripts and checks
- zero dependencies, works on any Linux with /proc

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
cd daily-tools/tools/linuxhealth
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
linuxhealth --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py` | the full report |
| `python src/main.py --top 10` | ten processes instead of five |
| `python src/main.py --path /var` | report on another filesystem |
| `python src/main.py --json` | machine readable output |

## Command Examples

```bash
python src/main.py --top 3
```

Prints the report with three processes. Exit code 0, or 1 if a required /proc file is missing.

```bash
python src/main.py --json | python -c "import json,sys; print(json.load(sys.stdin)['memory']['used_percent'])"
```

The JSON output is stable, so you can pull one field out of it in a check.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported (needs /proc and systemctl) |
| macOS | not tested |
| Windows | not tested |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

****cannot read /proc/meminfo****

This tool needs Linux with /proc mounted. Inside a container, make sure /proc is mounted normally.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Reads `/proc` and runs `systemctl --failed`; it never changes system state.
- No root required and no network access.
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
