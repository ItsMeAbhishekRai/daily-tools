<p align="center"><img src="screenshots/preview.png" alt="jsonfmt demo" width="820"></p>

# jsonfmt

Format, minify and validate JSON, with the exact line and column when it breaks.

![demo](screenshots/demo.gif)

## Introduction

`python -m json.tool` reformats JSON but its error message is a bare exception.
`jsonfmt` formats, minifies and validates, and when the file is broken it prints
the line and column with the offending line underneath, so you can see the comma
you left behind.

Keys can be sorted, and it never reorders arrays - that would change meaning.

Category: **Developer Tools** &nbsp;|&nbsp; Difficulty: **easy** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- pretty print with any indent, or minify to one line
- validate without printing, for CI
- errors show line, column and the line itself
- `--sort-keys` for stable diffs
- reads stdin when no file is given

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
cd daily-tools/tools/jsonfmt
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
jsonfmt --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py data.json` | pretty print |
| `python src/main.py data.json --minify` | one line |
| `python src/main.py data.json --validate` | check it, print nothing |
| `python src/main.py data.json --indent 4 --sort-keys` | four spaces, sorted keys |

## Command Examples

```bash
python src/main.py broken.json
```

Shows the line, the column and the line itself.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | supported |
| Windows | supported (PowerShell or cmd) |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

****exit code 1 with no output****

That is `--validate` working: the file is valid and nothing was printed.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Reads only the file you name and writes to stdout.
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
