# sslmon - usage

Certificate expiry, issuer and names for a host, with a warning threshold.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py github.com`

check a host

### `python src/main.py example.com -w 30`

warn at 30 days instead of 14

### `python src/main.py example.com -p 8443`

another port


### `python src/main.py --file cert.pem`

Read a saved PEM certificate instead of connecting - useful for a host you cannot reach from here.

## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- Dates are read in UTC, the way certificates store them.
