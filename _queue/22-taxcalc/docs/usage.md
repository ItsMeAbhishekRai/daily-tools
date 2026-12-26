# taxcalc - usage

Estimate Indian income tax under the old and new regimes, side by side.

## Quick start

```bash
python src/main.py --income 1500000 --salaried
```

## Options

### `python src/main.py --income 1500000 --salaried`

compare both regimes for a salaried income

### `python src/main.py --income 1500000 --salaried --deductions 200000`

add old-regime deductions such as 80C and 80D

### `python src/main.py --income 1200000 --json`

machine-readable report for a script

### `python src/main.py --income 1500000 --salaried --slabs slabs.json`

use your own slab data from a JSON file

## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 2 | bad arguments, or the input could not be read |

## Notes

- Built-in figures are FY 2025-26 (AY 2026-27) for a resident individual below 60.
- Tax rates change with each Finance Act: pass `--slabs FILE` to use another year.
- Amounts accept commas and underscores: `15,00,000` or `1_500_000`.
- `--deductions` applies to the old regime only; the new regime ignores it.
- The result is an estimate, not tax advice.

## What is calculated

| Line | How |
| --- | --- |
| Standard deduction | Rs 50,000 old / Rs 75,000 new, with `--salaried`, never more than income |
| Other deductions | `--deductions`, old regime only, never more than income left |
| Tax before rebate | slab table applied to taxable income |
| Rebate 87A | old: up to Rs 12,500 if taxable income <= Rs 5 lakh; new: up to Rs 60,000 if taxable income <= Rs 12 lakh |
| Marginal relief | new regime: income just over Rs 12 lakh pays only the excess; surcharge: capped at the threshold bill plus the excess |
| Surcharge | 10% > Rs 50 lakh, 15% > Rs 1 crore, 25% > Rs 2 crore, 37% > Rs 5 crore (old only) |
| Cess | 4% of tax plus surcharge |
| Effective rate | total tax / gross income |

## Custom slabs JSON

```json
{
  "label": "FY 2026-27 (example)",
  "cess_rate": 0.04,
  "regimes": {
    "old": {
      "slabs": [[250000, 0.0], [500000, 0.05], [1000000, 0.20], [null, 0.30]],
      "standard_deduction": 50000,
      "allows_deductions": true,
      "rebate": {"limit": 500000, "max": 12500, "marginal_relief": false},
      "surcharge": [[5000000, 0.10], [10000000, 0.15], [20000000, 0.25], [50000000, 0.37]],
      "max_surcharge": 0.37
    },
    "new": {
      "slabs": [[400000, 0.0], [800000, 0.05], [1200000, 0.10], [1600000, 0.15], [2000000, 0.20], [2400000, 0.25], [null, 0.30]],
      "standard_deduction": 75000,
      "allows_deductions": false,
      "rebate": {"limit": 1200000, "max": 60000, "marginal_relief": true},
      "surcharge": [[5000000, 0.10], [10000000, 0.15], [20000000, 0.25]],
      "max_surcharge": 0.25
    }
  }
}
```

The last slab entry must be `[null, rate]`; upper limits must increase, and
every rate must be between 0 and 1. A file over 256 KB is refused.

## Using it in a script

```bash
python src/main.py --income 1500000 --salaried --json | python -c "import json,sys; d=json.load(sys.stdin); print(d['cheaper'], d['savings'])"
```
