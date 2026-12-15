# linuxhealth - usage

One screen, one command: is this Linux box healthy or not?

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py`

the full report

### `python src/main.py --top 10`

ten processes instead of five

### `python src/main.py --path /var`

report on another filesystem

### `python src/main.py --json`

machine readable output


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- `load.per_cpu` above 1.0 means work is queuing up.
