# hashcheck - usage

Create and verify sha256 manifests, in the format sha256sum already understands.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py --create a.bin b.conf > SHA256SUMS`

write a manifest

### `python src/main.py -f SHA256SUMS`

verify a manifest

### `python src/main.py -f SHA256SUMS -d /mnt/usb`

verify against another folder

### `python src/main.py -f SHA256SUMS -q`

only show problems


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- The manifest also verifies with `sha256sum -c`.
