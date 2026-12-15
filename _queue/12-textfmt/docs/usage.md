# textfmt - usage

Clean up pasted text: trim, dedupe, sort, collapse blanks, wrap, change case.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py notes.txt --trim --dedupe`

clean a file

### `pbpaste | python src/main.py --trim --no-blank`

clean the clipboard on macOS

### `python src/main.py list.txt --sort --case lower`

sort a list case-insensitively

### `python src/main.py essay.txt --wrap 72`

wrap long lines


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- Cleanups always run in the same order, so the output is reproducible.
