<p align="center"><img src="screenshots/preview.png" alt="currency demo" width="820"></p>

# currency

Convert between currencies from a rates file you keep, offline and with no API key.

![demo](screenshots/demo.gif)

## Introduction

Most currency converters want a network call, an API key or an account. This one
reads a single JSON rates file that you control and converts with plain decimal
arithmetic. You decide how fresh the rates are and where they came from; the tool
just does the sums and shows you the date on the file so you can judge them.

Category: **Daily Utilities** &nbsp;|&nbsp; Difficulty: **easy** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- Convert `AMOUNT FROM TO` using cross-rates from any rates file, no network
- `--all` converts one amount into every currency in the file
- `--list` shows the currencies and rates in the file
- Exact decimal arithmetic (no float drift), rounded half-up to two places
- Indian digit grouping for INR (`12,34,567.50`), thousands elsewhere
- Validates the file: bad codes, duplicate keys, zero/negative/NaN rates, impossible dates, oversized files
- `--rates -` reads the rates file from stdin; `--json` for scripts
- Standard library only, writes nothing, no API key

## Screenshots / Demo

`screenshots/demo.gif` is a recording of the real thing: the commands in
`meta.json` are executed, their output captured, and the result played back frame
by frame. If the tool breaks, the demo breaks with it.

The still above is the final frame, saved as `screenshots/preview.png`.

## System Requirements

- Python 3.10 or newer
- No external dependencies - standard library only
- No root or sudo needed

## Installation

```bash
git clone https://github.com/ItsMeAbhishekRai/daily-tools.git
cd daily-tools/_queue/22-currency
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
currency --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py 100 USD INR --rates rates.json` | convert one amount |
| `python src/main.py 50 USD --all --rates rates.json` | convert into every currency in the file |
| `python src/main.py --list --rates rates.json` | list the currencies and rates |
| `python src/main.py 100 USD INR --rates rates.json --json` | machine-readable output |
| `cat rates.json \| python src/main.py 100 USD INR --rates -` | read the rates file from stdin |

## Command Examples

```bash
python src/main.py 100 USD INR --rates rates.json
```

Prints the converted amount, the rate used and the date of the rates file.

```bash
python src/main.py 50 USD --all --rates rates.json
```

One amount converted into every currency the file lists.

```bash
python src/main.py --list --rates rates.json
```

Shows what the file contains before you rely on it.

## The rates file

```json
{
  "base": "USD",
  "date": "2026-12-26",
  "rates": {"USD": 1, "INR": 84.2, "EUR": 0.92}
}
```

`rates` maps a three-letter code to units of that currency per one unit of
`base`. `base` and `date` are optional. A flat `{"USD": 1, "INR": 84.2}` object
works too. See [docs/usage.md](docs/usage.md) for every rule the file is checked
against.

## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 2 | bad arguments, unreadable rates file, unknown currency or bad amount |

## Troubleshooting

- **`cannot read rates file ...`** - pass `--rates FILE`, or create `rates.json` in the current directory.
- **`unknown currency XYZ`** - the message lists the codes your file actually has; check the spelling or add the code to the file.
- **`rate for ... must be a JSON number`** - quote the rate? remove the quotes; a rate is a bare number.
- **`duplicate key`** - the same currency (or JSON key) appears twice; keep one.

## License

MIT - see [LICENSE](LICENSE).
