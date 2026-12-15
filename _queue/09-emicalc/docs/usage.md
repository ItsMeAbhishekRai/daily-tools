# emicalc - usage

Loan EMI, total interest and a year-by-year repayment summary.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py 500000 --rate 9.5 --months 60`

EMI for a 5 lakh loan

### `python src/main.py 500000 --rate 9.5 --months 60 --schedule`

with a yearly breakdown

### `python src/main.py 200000 --rate 0 --months 24`

an interest free loan


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- The schedule assumes the rate stays fixed for the whole tenure.
