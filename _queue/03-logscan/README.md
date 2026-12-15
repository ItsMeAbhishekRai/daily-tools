<p align="center"><img src="screenshots/preview.png" alt="logscan demo" width="820"></p>

# logscan

Summarise an nginx or Apache access log: top IPs, status codes, error rate.

![demo](screenshots/demo.gif)

## Introduction

After a traffic spike the four things you actually want are: who is hitting you,
what they asked for, what broke, and how much you served. `awk` one-liners for
that are everywhere and nobody remembers them.

`logscan` reads the common and combined log formats - what nginx and Apache write
by default - and prints those four answers. Lines it cannot parse are counted,
not fatal.

Category: **Cyber Security** &nbsp;|&nbsp; Difficulty: **medium** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- top IPs by request count
- status code breakdown and error rate for 4xx and 5xx
- top requested paths
- bytes served, method counts, and unparsed line count
- `--json` for further processing, reads stdin when no file is given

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
cd daily-tools/tools/logscan
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
logscan --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py access.log` | summarise a log file |
| `python src/main.py access.log --top 20` | longer tables |
| `tail -1000 access.log | python src/main.py` | read from stdin |
| `python src/main.py access.log --json` | JSON output |

## Command Examples

```bash
python src/main.py access.log --top 3
```

Shows the error rate, status counts and the three busiest IPs and paths.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | supported |
| Windows | supported (PowerShell or cmd) |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

****no access-log lines found****

The file is not in common or combined log format. Check one line: it should start with an IP and contain a quoted request.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Reads the log file you name and nothing else. No network access.
- IP addresses are only counted and printed - nothing is blocked or changed.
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
