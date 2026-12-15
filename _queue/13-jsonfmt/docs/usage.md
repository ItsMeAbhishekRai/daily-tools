# jsonfmt - usage

Format, minify and validate JSON, with the exact line and column when it breaks.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py data.json`

pretty print

### `python src/main.py data.json --minify`

one line

### `python src/main.py data.json --validate`

check it, print nothing

### `python src/main.py data.json --indent 4 --sort-keys`

four spaces, sorted keys


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- Arrays are never reordered; only object keys are sorted, and only when asked.
