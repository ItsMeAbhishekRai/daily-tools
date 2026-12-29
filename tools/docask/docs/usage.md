# docask - usage

Ask questions about your own notes, offline: retrieval first, model optional.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py notes --ask 'how do I rotate logs'`

list the best passages

### `python src/main.py notes --ask 'rotate logs' --top 5`

more passages

### `python src/main.py notes --ask 'rotate logs' --model llama3.2`

a written answer

### `python src/main.py notes --ask 'logs' --json`

JSON output


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- Scoring is TF-IDF style weighting, not a language model: the same question always gives the same passages.
