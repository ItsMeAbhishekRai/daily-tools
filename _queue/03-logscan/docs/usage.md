# logscan - usage

Summarise an nginx or Apache access log: top IPs, status codes, error rate.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py access.log`

summarise a log file

### `python src/main.py access.log --top 20`

longer tables

### `tail -1000 access.log | python src/main.py`

read from stdin

### `python src/main.py access.log --json`

JSON output


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- Common and combined log formats are understood; anything else is counted as unparsed.
