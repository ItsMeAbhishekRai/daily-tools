# organizer - usage

Sort a messy folder into subfolders by file type, with a dry run and collision-safe moves.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py ~/Downloads`

preview where each file would go (dry run)

### `python src/main.py ~/Downloads --apply`

move the files into category folders

### `python src/main.py ~/Downloads --by ext --apply`

move files into one folder per extension

### `python src/main.py ~/Downloads --include-hidden`

include dotfiles in the plan

### `python src/main.py ~/Downloads --apply --json`

machine-readable plan and result


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- Only the top level of the folder is scanned; subfolders are left alone.
- Dotfiles are skipped unless `--include-hidden` is passed.
- An unknown or missing extension goes to `Other` (or `other` with `--by ext`).
- Destination folder names are a fixed category or a sanitised lower-case extension, so a filename can never choose a path.
- A move is done with a hard link plus unlink where the filesystem supports it, so an existing destination is never overwritten.
- The scan refuses a folder with more than 50,000 entries.
