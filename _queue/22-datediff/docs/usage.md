# datediff - usage

Count days and working days between two dates, skipping weekends and holidays.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py 2026-12-01 2026-12-31`

days and working days between two dates

### `python src/main.py 2026-12-01 2026-12-31 --inclusive`

count both ends

### `python src/main.py 2026-01-01 2026-01-31 --weekend fri,sat`

a different work week

### `python src/main.py 2026-12-01 2026-12-31 --holidays holidays.txt`

subtract your holiday list

### `python src/main.py 2026-12-01 2026-12-31 --holidays holidays.txt --json`

machine-readable output


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- Without `--inclusive` the end date is not counted, so 2026-12-01 to 2026-12-31 is 30 days.
- A holiday that falls on a weekend day is not counted twice - it is already a day off.
- `--weekend` takes any comma-separated list from mon, tue, wed, thu, fri, sat, sun, or `none`.
- Holidays are plain YYYY-MM-DD dates, one per line; `#` starts a comment and blank lines are skipped.
- `--json` prints the same numbers plus `holiday_dates`, the dates inside the range that were hit.
