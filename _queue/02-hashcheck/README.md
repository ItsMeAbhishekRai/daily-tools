<p align="center"><img src="screenshots/preview.png" alt="hashcheck demo" width="820"></p>

# hashcheck

Create and verify sha256 manifests, in the format sha256sum already understands.

![demo](screenshots/demo.gif)

## Introduction

This is a file integrity monitor for people who do not want a daemon. `sha256sum`
tells you `FAILED` and nothing else; `hashcheck` tells you which file is missing,
which one changed, and shows both hashes so you can see it yourself.

The manifest format is plain `sha256sum` output, so it works both ways: files you
already have keep working, and manifests you create here verify with the standard
tool.

Category: **Cyber Security** &nbsp;|&nbsp; Difficulty: **medium** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- create a manifest from any set of files
- verify a manifest and get a reason per file: ok, missing, unreadable, mismatch
- mismatches print the expected and the actual hash
- `--quiet` for cron jobs that only want to hear about problems
- exit code 1 when anything fails, so it drops into CI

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
cd daily-tools/tools/hashcheck
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
hashcheck --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py --create a.bin b.conf > SHA256SUMS` | write a manifest |
| `python src/main.py -f SHA256SUMS` | verify a manifest |
| `python src/main.py -f SHA256SUMS -d /mnt/usb` | verify against another folder |
| `python src/main.py -f SHA256SUMS -q` | only show problems |

## Command Examples

```bash
python src/main.py --create app.bin > SHA256SUMS && python src/main.py -f SHA256SUMS
```

Create and verify in one line.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | supported |
| Windows | supported (PowerShell or cmd) |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

****every file shows MISS****

The manifest paths are relative to the folder you verify from. Use `-d` to point at the right base folder.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Reads the files you name, in chunks, and never writes to them.
- sha256 only - this is an integrity check, not a signature check.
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
