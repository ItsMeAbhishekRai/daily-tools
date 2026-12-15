<p align="center"><img src="screenshots/preview.png" alt="dirstat demo" width="820"></p>

# dirstat

Find out where your disk space went, sorted, in one screen.

![demo](screenshots/demo.gif)

## Introduction

`du -sh * | sort -h` gives you sizes but the output is hard to scan, and it walks
into folders you did not ask about. `dirstat` shows the biggest entries in one
folder with a bar, largest first.

Folders are measured recursively, symlinks are counted by their own size and
never followed, and unreadable files are skipped instead of raising.

Category: **Linux Tools** &nbsp;|&nbsp; Difficulty: **easy** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- sizes of the biggest entries in a folder, largest first
- a bar per row so you can see the shape of your disk at a glance
- folders measured recursively, symlinks never followed
- unreadable files skipped instead of crashing
- `--top N` to choose how many rows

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
cd daily-tools/tools/dirstat
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
dirstat --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py` | the current folder |
| `python src/main.py /var/log --top 20` | twenty biggest entries in a folder |

## Command Examples

```bash
python src/main.py ~/Downloads --top 5
```

Shows the five biggest entries, with a bar and the total.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | supported |
| Windows | supported (PowerShell or cmd) |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

****A folder takes a long time****

Folders are measured recursively. Point the tool at a deeper folder, or accept the wait on a big tree.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Reads directory metadata only; never opens or changes files.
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
