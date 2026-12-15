# dupfind - usage

Find duplicate files by content, and see how much space they waste.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py ~/Downloads`

scan a folder

### `python src/main.py . --min-size 1048576`

only files of 1 MB or more

### `python src/main.py . --json | jq '.wasted_bytes'`

how much space is wasted


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- Only same-size files are hashed, which is what keeps the scan quick.
