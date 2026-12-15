<p align="center"><img src="screenshots/preview.png" alt="textfmt demo" width="820"></p>

# textfmt

Clean up pasted text: trim, dedupe, sort, collapse blanks, wrap, change case.

![demo](screenshots/demo.gif)

## Introduction

Pasted text arrives with trailing spaces, duplicate lines, Windows line endings and
double blank lines. Fixing that by hand is the kind of work that should be one
command.

`textfmt` chains the cleanups you ask for, in a fixed order, and reads stdin when
you give it no file - so it drops into a pipe.

Category: **Developer Tools** &nbsp;|&nbsp; Difficulty: **easy** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- trim trailing whitespace and normalise line endings
- drop duplicate lines, keeping the first
- collapse repeated blank lines, or remove blanks entirely
- sort lines, optionally case-insensitively
- wrap at a column, change case to lower, upper or title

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
cd daily-tools/tools/textfmt
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
textfmt --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py notes.txt --trim --dedupe` | clean a file |
| `pbpaste | python src/main.py --trim --no-blank` | clean the clipboard on macOS |
| `python src/main.py list.txt --sort --case lower` | sort a list case-insensitively |
| `python src/main.py essay.txt --wrap 72` | wrap long lines |

## Command Examples

```bash
python src/main.py messy.txt --trim --dedupe --no-blank
```

The three cleanups most pasted text needs.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | supported |
| Windows | supported (PowerShell or cmd) |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

****blank lines disappeared****

`--no-blank` removes them. Drop the flag to keep single blank lines between paragraphs.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Reads only the file you name, writes only to stdout.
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
