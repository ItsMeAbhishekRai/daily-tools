# agecalc - usage

Exact age in years, months and days, plus the next birthday countdown.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py --dob 1995-04-12`

age today

### `python src/main.py --dob 1995-04-12 --on 2030-01-01`

age on a given date

### `python src/main.py --dob 2000-02-29`

leap day birthdays handled


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- A 29 February birthday is treated as 1 March in a non-leap year.
