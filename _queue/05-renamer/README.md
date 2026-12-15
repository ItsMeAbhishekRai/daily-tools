<p align="center"><img src="screenshots/preview.png" alt="renamer demo" width="820"></p>

# renamer

Bulk rename files with a pattern: dry-run first, collision-safe, undo file included.

![demo](screenshots/demo.gif)

## Introduction

Bulk renaming is the one file operation people get wrong once and then never
trust again. `renamer` shows the full mapping first, refuses to overwrite
anything, renames in two phases so name swaps cannot destroy a file, and can
write an undo file.

Dry-run is the default. Nothing on disk changes until you pass `--apply`.

Category: **Automation** &nbsp;|&nbsp; Difficulty: **medium** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- dry-run by default, with the full old to new mapping printed
- refuses a target that already exists, and refuses duplicate targets
- two-phase rename, so `a -> b` and `b -> a` both work
- `--undo-file` records the reverse mapping
- filter by extension, start the counter anywhere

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
cd daily-tools/tools/renamer
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
renamer --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py photos -p 'trip_{n:03d}'` | show the mapping |
| `python src/main.py photos -p 'trip_{n:03d}' --apply` | do it |
| `python src/main.py logs -p '{stem}-2026{ext}' -e log` | only .log files |
| `python src/main.py . -p 'img_{n:02d}{ext}' -s 10 --apply` | start counting at 10 |

## Command Examples

```bash
python src/main.py photos -p 'trip_{n:03d}'
```

A dry run: shows what would change and stops.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | supported |
| Windows | supported (PowerShell or cmd) |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

****refusing to apply****

A target already exists, or two files would land on the same name. Read the CANNOT APPLY list and change the pattern.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Only renames files inside the folder you name; folders are never touched.
- Never overwrites: a clash stops the run before anything moves.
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
