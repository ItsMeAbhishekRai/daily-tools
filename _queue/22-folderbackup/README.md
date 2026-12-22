<p align="center"><img src="screenshots/preview.png" alt="folderbackup demo" width="820"></p>

# folderbackup

Back up a folder to a timestamped zip, then prove the copy is intact.

![demo](screenshots/demo.gif)

## Introduction

folderbackup turns a folder into one timestamped zip, and then lets you prove the
copy is intact. Every file's sha256 is written into the archive as
`_backup_manifest.sha256`, in the same format `sha256sum` already understands, so
`verify` can re-hash the archive later and name every file that changed, went
missing or arrived without an entry.

It is deliberately careful rather than clever. Symlinks are reported, never
followed, so a backup cannot wander outside the folder you named. FIFOs and
sockets are skipped, so a stray pipe cannot hang it. Member names are built from
paths relative to the folder and anything that escapes it - `..`, a leading `/`,
a drive letter - is refused, because a member name is an instruction to whoever
extracts the archive. Byte and file-count limits stop an accidental 200 GB zip,
and an existing archive is never replaced without `--force`.

It is a copy, not a rotation policy: it never deletes an old backup.

Category: **Automation** &nbsp;|&nbsp; Difficulty: **medium** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- One command turns a folder into a timestamped zip, no daemon and no config file
- Every file's sha256 is written into the archive itself, in `sha256sum` format
- `verify` re-hashes the archive and names every changed, missing or unlisted file
- `list` shows what an archive holds without extracting it
- Symlinks are reported, never followed, so a backup cannot reach outside the folder
- Refuses to overwrite an existing archive unless you pass `--force`
- `--dry-run` shows exactly what would be archived
- Byte and file-count limits stop an accidental 200 GB archive
- Standard library only: zipfile, hashlib, argparse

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
| `python src/main.py backup FOLDER` | archive a folder into backup-<name>-<time>.zip |
| `python src/main.py backup FOLDER -o OUT.zip` | choose the archive path |
| `python src/main.py backup FOLDER --exclude node_modules --exclude '*.pyc'` | skip a folder prefix, a name or a glob, repeatable |
| `python src/main.py backup FOLDER --dry-run` | show what would be archived, write nothing |
| `python src/main.py backup FOLDER --max-mb 512 --max-files 20000` | refuse a folder over the limits instead of filling the disk |
| `python src/main.py verify OUT.zip` | re-hash every file against the stored manifest |
| `python src/main.py list OUT.zip` | show the stored files with sizes and dates |

## Command Examples

```bash
python src/main.py backup ~/notes -o notes-2026-12-22.zip
```

Archives the folder, prints the file count, the size before and after, the archive's own sha256 and how many manifest entries it carries. Exit code 1 means some file could not be read: the archive is then honestly labelled INCOMPLETE rather than silently short.

```bash
python src/main.py verify notes-2026-12-22.zip
```

Re-reads every member, hashes it and compares it with the manifest inside the archive. A file that changed, a member the manifest lists but the archive lost, a member with no manifest entry, and an unsafe member name (`../x`, `/x`, `C:/x`) each get their own line, and the exit code is 1.

```bash
python src/main.py list notes-2026-12-22.zip
```

The restore listing: every stored path with its size and the date it was archived, without unpacking anything.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | should work - standard library only |
| Windows | not tested |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

**`refusing path that escapes the folder`**

A path inside the folder resolved above it. That is the one thing this tool will not write into an archive, because extracting it would overwrite a file outside the folder you chose.

**`already exists - pass --force`**

Backups are never silently replaced. Pass `--force` when you mean it, or let the default name (which carries a timestamp) keep both.

**`the folder holds X, over the Y limit`**

The byte limit did its job. Raise `--max-mb`, or exclude the folders that make the archive big: `--exclude node_modules --exclude .git`.

**`INCOMPLETE - N file(s) could not be read`**

Some file was unreadable (usually permissions) and is not in the archive. The archive is still valid and every file in it verifies; fix the permissions and run it again.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- It reads the folder you name and writes one zip where you say; nothing else is touched
- Archive member names are built from paths relative to the folder, and any path that escapes it (`..`, a leading `/`, a drive letter) is refused
- Symlinks are never followed, so a link cannot pull `/etc` into the archive
- FIFOs, sockets and devices are skipped, so a stray pipe cannot hang the tool
- `verify` reports unsafe member names, so an archive from elsewhere can be checked before anyone extracts it
- Byte and file-count limits bound the work, and files are read in 1 MiB chunks so a large file cannot exhaust memory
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
