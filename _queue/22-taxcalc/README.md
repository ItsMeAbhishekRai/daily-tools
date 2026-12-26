<p align="center"><img src="screenshots/preview.png" alt="taxcalc demo" width="820"></p>

# taxcalc

Estimate Indian income tax under the old and new regimes, side by side.

![demo](screenshots/demo.gif)

## Introduction

Taxcalc compares the old and new Indian income tax regimes for the same income in one table: taxable income, rebate 87A, surcharge, cess and total tax, then tells you which regime is cheaper. It is plain arithmetic on the numbers you type in, with no network and no files written.

Category: **Daily Utilities** &nbsp;|&nbsp; Difficulty: **medium** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- Old vs new regime side by side: taxable income, rebate 87A, surcharge, cess, total tax and effective rate
- FY 2025-26 (AY 2026-27) slab data built in, and `--slabs FILE` to load any other year's rates from JSON
- Salaried standard deduction (Rs 50,000 old / Rs 75,000 new) with `--salaried`
- Section 87A rebate and marginal relief, plus surcharge marginal relief at each threshold
- Indian digit grouping (15,00,000) and `--json` for scripts
- Pure arithmetic: no network, no files written, standard library only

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
cd daily-tools/_queue/22-taxcalc
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
taxcalc --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py --income 1500000 --salaried` | compare both regimes for a salaried income |
| `python src/main.py --income 1500000 --salaried --deductions 200000` | add old-regime deductions such as 80C and 80D |
| `python src/main.py --income 1200000 --json` | machine-readable report for a script |
| `python src/main.py --income 1500000 --salaried --slabs slabs.json` | use your own slab data from a JSON file |

## Command Examples

```bash
python src/main.py --income 1500000 --salaried
```

Prints the old and new regime bills next to each other and names the cheaper one.

```bash
python src/main.py --income 1500000 --salaried --deductions 200000 --json
```

Deductions apply to the old regime only; the JSON keeps both bills and the savings.

```bash
python src/main.py --income 1500000 --salaried --slabs my-slabs.json
```

When the Finance Act changes, update the slab JSON and pass it here.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | not tested |
| Windows | not tested |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

**The numbers do not match the income tax portal**

The built-in slab data is FY 2025-26 (AY 2026-27) for a resident individual below 60. If the Finance Act changed rates, pass `--slabs FILE` with the current slabs. HRA, 80D and other deductions must be entered as a total in `--deductions`.

**taxcalc: income must be a number**

Amounts may contain commas or underscores (15,00,000 or 1_500_000) but no currency symbol or words.

**taxcalc: slabs file is not valid JSON**

Check the file with `python -m json.tool slabs.json`. The top slab entry must be `[null, rate]`.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Reads only the income and deductions you pass and, if asked, one JSON slabs file capped at 256 KB
- Writes no files and makes no network connections
- No credentials, no telemetry
- The tool never sends your data anywhere unless the description above says it
  talks to the network
- No telemetry, no analytics, no tracking
- This tool needs no credentials: it makes no network calls and reads no API keys

## License

MIT - see [LICENSE](LICENSE).

## Author / Credits

Built by [Abhishek Rai](https://github.com/ItsMeAbhishekRai) as part of
[daily-tools](https://github.com/ItsMeAbhishekRai/daily-tools) - one new tool
every day.

Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md) and
[SECURITY.md](SECURITY.md).
