<p align="center"><img src="screenshots/preview.png" alt="folderbackup demo" width="820"></p>

# folderbackup

Zip a folder with a timestamp, get its sha256, and list or verify the result.

![demo](screenshots/demo.gif)

## Introduction

Backing up a folder should not need a GUI, a cloud account or a remembered command
line. `folderbackup` zips a folder under a timestamped name, prints the sha256 of
the archive it just wrote, checks every member's CRC straight away, and can list or
verify an archive later.

It is careful with the things that usually go wrong in a backup script. Symlinks
are never followed out of the folder you named. Files over a size limit and
folders matching `--exclude` are skipped and counted, not silently dropped. An
existing archive is never overwritten without `--force`. `--reproducible` zeroes
the member timestamps so the same tree always produces the same sha256, which makes
"is this backup the same as yesterday's?" a single comparison. And when it lists an
archive it tells you whether any member name would escape the folder on extraction.

Category: **Automation** &nbsp;|&nbsp; Difficulty: **medium** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- One command: timestamped zip of a folder, plus the sha256 of the finished file
- Verifies every member's CRC immediately after writing, and again on `--verify`
- `--dry-run` lists exactly what would go in, and writes nothing
- `--exclude` globs on the relative path or the file name, repeatable
- Symlinks are skipped by default; a link pointing outside the folder is never followed
- `--max-file-size` and `--max-files` keep a runaway backup bounded
- Refuses to overwrite an existing archive without `--force`
- `--reproducible` gives byte-identical archives for an unchanged tree
- `--list` flags member names that would escape on extraction (zip-slip)
- `--json` output for scripts; standard library only, no dependencies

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
cd daily-tools/_queue/22-folderbackup
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
folderbackup --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py photos` | zip the photos folder, named photos-<timestamp>.zip |
| `python src/main.py photos --dry-run` | see what would be archived, write nothing |
| `python src/main.py photos --out /mnt/backup --exclude '*.tmp' --exclude cache` | write elsewhere, skipping temp files and the cache folder |
| `python src/main.py photos --reproducible --name nightly.zip` | a fixed name and a checksum that only changes when the content does |
| `python src/main.py --list backups/photos-20261221-093000.zip` | list the contents and flag any unsafe member name |
| `python src/main.py --verify backups/photos-20261221-093000.zip` | decompress every member and check its CRC |
| `python src/main.py notes --json` | machine-readable summary of the backup |

## Command Examples

```bash
python src/main.py notes --out backups --name notes.zip --reproducible
```

Writes `backups/notes.zip`, then prints the file count, the unpacked size, the sha256 and the verification result.

```bash
python src/main.py projects --exclude node_modules --exclude '*.pyc' --max-file-size 52428800
```

Skips the folders and files a source tree should not carry, and refuses anything over 50 MiB, counting what it skipped.

```bash
python src/main.py --verify backups/notes.zip
```

Exit code 0 when every member's CRC matches, 1 when one is damaged.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | not tested |
| Windows | not tested |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

****`folderbackup: ... already exists; pass --force to overwrite it`****

Two runs in the same second produce the same timestamped name. Either wait a second, or pass `--name` to choose the file name, and `--force` to replace it.

****`skipped 3 (symlink 2, over the size limit 1)`****

Expected: symlinks are not followed by default, and files over `--max-file-size` are left out. Pass `--follow-symlinks` for links inside the folder, or raise the limit with `--max-file-size`.

****`folderbackup: ... has 1 unsafe member name(s)`****

The archive contains a member like `../evil.txt`. Do not extract it; the archive did not come from this tool, which only ever writes names relative to the folder.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Archive member names are always relative to the folder you named: no absolute paths, no `..`, so an archive this tool writes cannot escape on extraction
- Symlinks are not followed unless you pass `--follow-symlinks`, and never when the link resolves outside the folder
- `--list` never decompresses: it reads the archive index only, so a hostile archive cannot expand in memory; `--verify` refuses an archive that declares more than `--max-bytes` or more than 200000 members
- An existing archive is not overwritten without `--force`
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
