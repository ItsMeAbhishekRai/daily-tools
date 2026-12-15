# gstcalc - usage

Add or remove GST, split into CGST and SGST, without opening a website.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py 1000 --rate 18`

add 18% GST to 1000

### `python src/main.py 1180 --rate 18 --mode remove`

find the base price of a gross amount

### `python src/main.py 2500 --rate 12 --split`

show CGST and SGST

### `python src/main.py 1000 --rate 18 --json`

JSON output


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- Rounding is half-up, which is what most Indian invoices use.
