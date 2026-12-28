# Changelog

All notable changes to organizer are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## Unreleased

Nothing yet.

## [0.1.0] - 2026-12-28

### Added

- Sorts one folder into Images, Documents, Audio, Video, Archives, Code, Installers, Fonts and Other
- `--by ext` groups files by their own extension instead
- Dry run by default; `--apply` performs the planned moves
- Collision-safe: an existing destination is never overwritten, a numbered name is used
- Skips symlinks, directories, special files and dotfiles by default
- Refuses a symlinked target folder or symlinked destination folder
- `--json` prints the plan and result for scripts; exit 1 when a move fails
- Bounded scan: refuses a folder with more than 50,000 entries
