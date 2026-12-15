<p align="center"><img src="screenshots/preview.png" alt="dupfind demo" width="820"></p>

# dupfind

Find duplicate files by content, and see how much space they waste.

![demo](screenshots/demo.gif)

## Introduction

Duplicate finders that compare names find nothing; ones that compare every file
find everything, slowly. `dupfind` groups files by size first and only hashes the
ones that could possibly match, so it stays fast on big folders and never reports
a false positive.

Groups are ordered by wasted space, so the first thing you see is the thing worth
deleting.

Category: **Automation** &nbsp;|&nbsp; Difficulty: **medium** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- groups by size, then confirms with sha256 - no false positives
- sorted by wasted space, biggest first
- `--min-size` to ignore small files
- `--json` for scripting
- exit code 1 when duplicates exist, so it works as a check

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
cd daily-tools/tools/dupfind
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
dupfind --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py ~/Downloads` | scan a folder |
| `python src/main.py . --min-size 1048576` | only files of 1 MB or more |
| `python src/main.py . --json | jq '.wasted_bytes'` | how much space is wasted |

## Command Examples

```bash
python src/main.py dupes
```

Two identical files found, with the space they waste.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | supported |
| Windows | supported (PowerShell or cmd) |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

****no duplicates found but I can see them****

Files must be byte-identical. Two photos that look the same are different files.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Reads files to hash them; never deletes, moves or modifies anything.
- Symlinks are skipped so a loop cannot pull the scan outside the folder.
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
