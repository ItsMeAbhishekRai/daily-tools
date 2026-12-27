# currency - usage

Convert between currencies from a rates file you keep, offline and with no API key.

## Quick start

```bash
python src/main.py --help
```

## The rates file

`currency` never fetches a rate. It reads one JSON file you keep and update
yourself. By default it looks for `rates.json` in the current directory; pass
`--rates FILE` to use another path, or `--rates -` to read stdin.

```json
{
  "base": "USD",
  "date": "2026-12-26",
  "rates": {
    "USD": 1,
    "INR": 84.2,
    "EUR": 0.92
  }
}
```

- `rates` is the only required part: currency code -> units of that currency per
  one unit of `base` (or of any single reference currency when `base` is omitted).
- `base` and `date` are optional. If `base` is given it must also appear in
  `rates`; if `date` is given it must be a real `YYYY-MM-DD` date.
- Codes are three letters and case-insensitive (`usd` is stored as `USD`).
- Every rate must be a positive JSON number. Strings, booleans, `0`, negatives,
  `NaN` and `Infinity` are refused.
- A file written twice with the same key, or with two spellings of one code, is
  refused rather than silently keeping the last one.
- A flat object such as `{"USD": 1, "INR": 84.2}` is also accepted.

Conversions are cross-rates, so `base` does not have to be one of the two
currencies you convert between: `USD -> INR` is `rate[INR] / rate[USD]`.

## Options

### `python src/main.py 100 USD INR --rates rates.json`

convert one amount and print the result, the rate and the file's date

### `python src/main.py 50 USD --all --rates rates.json`

convert the amount into every currency in the file

### `python src/main.py --list --rates rates.json`

list the currencies and rates in the file

### `python src/main.py 100 USD INR --rates rates.json --json`

machine-readable output

### `cat rates.json | python src/main.py 100 USD INR --rates -`

read the rates file from stdin

## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 2 | bad arguments, unreadable rates file, unknown currency or bad amount |

## Notes

- Amounts are parsed as exact decimals (never floats), so `0.1 + 0.2` style
  rounding drift cannot creep into a conversion. The result is rounded half-up
  to two decimal places.
- INR amounts are grouped the Indian way (`12,34,567.50`); other currencies use
  thousands (`1,234,567.50`).
- The rates file is capped at 256 KB and 1,000 currencies, amounts at 10^18, and
  the converted result at 10^24; anything larger is refused with a message.
- Nothing is written, no network call is made and no API key is read.
