<p align="center"><img src="screenshots/preview.png" alt="organizer demo" width="820"></p>

# organizer

Sort a messy folder into subfolders by file type, with a dry run and collision-safe moves.

![demo](screenshots/demo.gif)

## Introduction

Downloads folders, camera dumps and shared drives turn into a pile of mixed
files. `organizer` looks at one folder and plans where each regular file should
go - into a category folder such as `Images`, `Documents` or `Archives`, or one
folder per extension with `--by ext`.

Nothing moves by default. You see the exact plan first, and only `--apply`
performs it. A move never overwrites an existing file: a name that is already
taken gets ` (1)`, ` (2)` and so on. Symlinks, folders, special files and
dotfiles (unless `--include-hidden`) are left exactly where they are.

Category: **Automation** &nbsp;|&nbsp; Difficulty: **easy** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- Sorts one folder into Images, Documents, Audio, Video, Archives, Code, Installers, Fonts and Other
- `--by ext` groups files by their own extension instead
- Dry run by default; `--apply` performs the planned moves
- Collision-safe: an existing destination is never overwritten, a numbered name is used
- Skips symlinks, directories, special files and dotfiles by default
- Refuses a symlinked target folder or symlinked destination folder
- `--json` prints the plan and result for scripts; exit 1 when a move fails
- Bounded scan: refuses a folder with more than 50,000 entries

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
cd daily-tools/_queue/22-organizer
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
organizer --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py ~/Downloads` | preview where each file would go (dry run) |
| `python src/main.py ~/Downloads --apply` | move the files into category folders |
| `python src/main.py ~/Downloads --by ext --apply` | move files into one folder per extension |
| `python src/main.py ~/Downloads --include-hidden` | include dotfiles in the plan |
| `python src/main.py ~/Downloads --apply --json` | machine-readable plan and result |

## Command Examples

```bash
python src/main.py ~/Downloads
```

Shows every planned move as `destination  <-  source` and changes nothing.

```bash
python src/main.py ~/Downloads --apply
```

Moves the files, creates only the folders that are needed, and prints what moved.

```bash
python src/main.py ~/Downloads --by ext --apply --json
```

One folder per extension, with a JSON summary for a script.

## How it works

`organizer` reads the top level of one folder with `os.scandir`, keeps only
regular files, and asks `folder_for()` where each one belongs. The plan is
printed before anything moves.

With `--apply`, each move creates the destination folder if needed and then
moves the file without overwriting: a hard link is made to the new name (which
fails if the name exists) and the old name is removed. If a name is already
taken, the plan picks `name (1).ext`, `name (2).ext`, and so on.

Symlinks are never followed. A symlinked target folder, a symlinked category
folder, a category name that is a regular file, and any destination that would
resolve outside the target folder are all refused with exit code 2.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | not tested |
| Windows | not tested |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

**`organizer: dry run ...` and nothing moved**

That is the default. Pass `--apply` when the plan looks right.

**`destination exists and is not a folder`**

A file in the target folder has the same name as a category folder. Rename or move it first.

**`refusing to organize a symlinked folder`**

Pass the real folder path instead of a symlink to it.

**`failed ... destination exists`**

A file appeared in the destination between the plan and the move. Nothing was overwritten; run it again.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Reads only the folder you name; writes only inside that folder
- Never follows symlinks and refuses a symlinked target or destination folder
- Never overwrites an existing file
- Makes no network calls and uses no credentials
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
