# aitext - usage

Summarise, rewrite or explain text with a model that runs on your machine.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py notes.txt`

summarise a file with the local model

### `python src/main.py notes.txt --task rewrite`

tighten the wording

### `python src/main.py notes.txt --dry-run`

see the prompt, send nothing

### `cat log.txt | python src/main.py -t explain`

explain piped text


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- Input over 12000 characters is truncated, and the prompt says so.
