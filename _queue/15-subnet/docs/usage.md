# subnet - usage

IPv4 and IPv6 subnet calculator: mask, range, hosts, and splitting.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py 192.168.1.10/24`

everything about one network

### `python src/main.py 10.0.0.0/8 --split 4`

divide it into four

### `python src/main.py 2001:db8::/32`

IPv6


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- Splitting pads to the next power of two, then returns the first N subnets.
