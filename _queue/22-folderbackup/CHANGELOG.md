# Changelog

All notable changes to folderbackup are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## Unreleased

Nothing yet.

## [0.1.0] - 2026-12-15

### Added

- One command turns a folder into a timestamped zip, no daemon and no config file
- Every file's sha256 is written into the archive itself, in `sha256sum` format
- `verify` re-hashes the archive and names every changed, missing or unlisted file
- `list` shows what an archive holds without extracting it
- Symlinks are reported, never followed, so a backup cannot reach outside the folder
- Refuses to overwrite an existing archive unless you pass `--force`
- `--dry-run` shows exactly what would be archived
- Byte and file-count limits stop an accidental 200 GB archive
- Standard library only: zipfile, hashlib, argparse
