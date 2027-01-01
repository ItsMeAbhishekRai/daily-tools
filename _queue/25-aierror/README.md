<p align="center"><img src="screenshots/preview.png" alt="aierror demo" width="820"></p>

# aierror

Explain a Python, JavaScript or Java stack trace in plain language, locally, with no model and no API key.

![demo](screenshots/demo.gif)

## Introduction

A stack trace tells you the exception class and a pile of file names. What you
want is three lines: what the error means, which line of *your* code raised it,
and what usually causes it. `aierror` reads a traceback and prints exactly that.

The explanation comes from a built-in table of common errors - `ValueError`,
`KeyError`, `FileNotFoundError`, `TypeError`, `NullPointerException` and
friends - with the likely causes and the next thing to try. No model is
downloaded, no API key is needed and nothing leaves the machine.

Category: **AI Tools** &nbsp;|&nbsp; Difficulty: **medium** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- Python tracebacks, including chained exceptions and `SyntaxError`
- Node and browser JavaScript stack traces
- Java stack traces, including `Caused by:` chains
- finds the innermost frame in *your* code, skipping the standard library,
  `site-packages`, `node_modules` and `java.*`
- plain-language meaning, likely causes and what to try for each common error
- `--json` for scripts, `--all` for every frame, stdin when no file is given
- bounded read: a 2 MiB cap, so a huge log cannot exhaust memory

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
cd daily-tools/_queue/25-aierror
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
aierror --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py crash.log` | explain a Python traceback in a file |
| `python src/main.py web.log` | explain a Node or browser stack trace |
| `tail -50 app.log \| python src/main.py` | read from stdin |
| `python src/main.py crash.log --json` | JSON report for scripts |
| `python src/main.py crash.log --all` | show every stack frame |

## Command Examples

```bash
python src/main.py crash.log
```

Prints the error, the line in your code that raised it, what the error means,
its likely causes, and what to try next.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | not tested |
| Windows | not tested |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

****no Python, JavaScript or Java stack trace found in the input****

The text has no recognisable traceback. Check that you passed the file with the
trace in it, and that the trace was not cut off before the exception line. Exit
code is 1 in this case.

**The location is labelled "library code"**

Every frame is in the standard library or a third-party package. The trace was
raised inside a library; the message and the cause list still apply.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Reads the file you name (or stdin) and nothing else. No network access.
- Reads at most 2 MiB of input and trims long fields.
- The explanations are a built-in table, not a model: nothing is sent anywhere.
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
