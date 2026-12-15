# dirstat - usage

Find out where your disk space went, sorted, in one screen.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py`

the current folder

### `python src/main.py /var/log --top 20`

twenty biggest entries in a folder


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- Sizes are apparent sizes from `lstat`, the same numbers `du --apparent-size` reports.
