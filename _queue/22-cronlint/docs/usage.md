# cronlint - usage

Check a crontab before you install it: syntax, plain-English meaning, next run times.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py crontab.txt`

check a file: every line, its meaning and its next runs

### `cat /etc/crontab | python src/main.py`

read from stdin instead of a file

### `python src/main.py crontab.txt --quiet`

only the lines with a warning or an error

### `python src/main.py crontab.txt --at 2026-12-17T09:36`

pin the reference time, so the output never drifts

### `python src/main.py crontab.txt --next 5`

show five upcoming runs per line

### `python src/main.py /etc/crontab --user-column`

the 6th field is the user, as in the system crontab

### `python src/main.py crontab.txt --json`

machine-readable output for a script


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- cron matches day-of-month OR day-of-week when both are restricted - not AND.
- Sunday is 0 or 7; both are accepted, and `7` is normalised to `0`.
- `@reboot` runs when the daemon starts, so it has no next run time.
- The next-run search looks five years ahead; a schedule with no match in that window is reported as never running.
- `%` in a command becomes a newline in cron unless you write `\%`.
