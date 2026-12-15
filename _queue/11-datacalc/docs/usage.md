# datacalc - usage

Work out how far your daily data allowance actually goes.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py --plan 1.5 --days 30`

daily allowance for a 1.5 GB plan

### `python src/main.py --plan 1.5 --activity hd`

hours of HD video per day

### `python src/main.py --plan 2 --activity video4k --mb-per-hour 7000`

your own figure

### `python src/main.py --list`

known activities and their data rates


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- 1 GB is treated as 1000 MB, which is how mobile operators bill.
