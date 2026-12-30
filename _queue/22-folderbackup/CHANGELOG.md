# Changelog

All notable changes to folderbackup are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## Unreleased

Nothing yet.

## [0.1.0] - 2026-12-21

### Added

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
