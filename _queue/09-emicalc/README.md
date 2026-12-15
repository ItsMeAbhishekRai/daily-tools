<p align="center"><img src="screenshots/preview.png" alt="emicalc demo" width="820"></p>

# emicalc

Loan EMI, total interest and a year-by-year repayment summary.

![demo](screenshots/demo.gif)

## Introduction

Banks quote an EMI and hope you do not ask what the loan costs in total. `emicalc`
shows the monthly payment, the interest you will pay over the life of the loan,
the total outgo, and how much of the principal is still left after each year.

It also handles a zero interest loan, which most calculators divide by zero on.

Category: **Daily Utilities** &nbsp;|&nbsp; Difficulty: **easy** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- EMI from principal, annual rate and tenure in months
- total interest and total payment
- year-by-year principal remaining and interest paid
- zero interest loans handled without a division by zero
- `--json` for spreadsheets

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
cd daily-tools/tools/emicalc
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
emicalc --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py 500000 --rate 9.5 --months 60` | EMI for a 5 lakh loan |
| `python src/main.py 500000 --rate 9.5 --months 60 --schedule` | with a yearly breakdown |
| `python src/main.py 200000 --rate 0 --months 24` | an interest free loan |

## Command Examples

```bash
python src/main.py 500000 --rate 9.5 --months 60 --schedule
```

EMI, total interest and the yearly table.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | supported |
| Windows | supported (PowerShell or cmd) |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

****EMI looks lower than the bank quoted****

Banks often add processing fees and insurance to the principal. Add them to the amount and compare again.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Offline arithmetic. No loan details leave your machine.
- The tool never sends your data anywhere unless the description above says it
  talks to the network
- No telemetry, no analytics, no tracking
- No secrets are stored; API keys, if any, are read from the environment

## License

MIT - see [LICENSE](LICENSE).

## Author / Credits

Built by [Abhishek Rai](https://github.com/ItsMeAbhishekRai) as part of
[daily-tools](https://github.com/ItsMeAbhishekRai/daily-tools) - one new tool
every day.

Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md) and
[SECURITY.md](SECURITY.md).
