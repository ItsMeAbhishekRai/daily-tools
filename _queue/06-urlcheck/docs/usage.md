# urlcheck - usage

Check a list of URLs, get status codes and response times, and a non-zero exit when one is down.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py https://a.example https://b.example`

check a few URLs

### `python src/main.py --file urls.txt`

check a list

### `python src/main.py --file urls.txt --timeout 3`

shorter timeout

### `python src/main.py --file urls.txt --json`

JSON output


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- Redirects are followed and the final status is reported.
