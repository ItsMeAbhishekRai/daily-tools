# renamer - usage

Bulk rename files with a pattern: dry-run first, collision-safe, undo file included.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py photos -p 'trip_{n:03d}'`

show the mapping

### `python src/main.py photos -p 'trip_{n:03d}' --apply`

do it

### `python src/main.py logs -p '{stem}-2026{ext}' -e log`

only .log files

### `python src/main.py . -p 'img_{n:02d}{ext}' -s 10 --apply`

start counting at 10


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- A pattern without `{ext}` keeps the original extension.
