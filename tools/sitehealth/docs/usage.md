# sitehealth - usage

Status, redirect, response time and certificate health for a URL, in one screen.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py https://example.com`

the full check

### `python src/main.py https://example.com -t 5`

shorter timeout

### `python src/main.py https://example.com -w 30 --json`

JSON, warn at 30 days


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- Redirects are followed; the final URL is reported.
