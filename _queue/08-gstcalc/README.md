<p align="center"><img src="screenshots/preview.png" alt="gstcalc demo" width="820"></p>

# gstcalc

Add or remove GST, split into CGST and SGST, without opening a website.

![demo](screenshots/demo.gif)

## Introduction

Two questions come up constantly: what does this price become after 18% GST, and
what was the price before GST if the invoice says 1180. `gstcalc` answers both,
splits the tax into CGST and SGST for intra-state invoices, and shows the working
so you can check it.

Everything is rounded to paise, half-up, the way invoices are.

Category: **Daily Utilities** &nbsp;|&nbsp; Difficulty: **easy** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- add GST to a base amount, or take it out of a gross amount
- CGST and SGST split for intra-state supply
- any rate: 0.25, 5, 12, 18, 28 or your own
- `--json` for scripts, `--quiet` for just the number
- half-up rounding to two decimals, like an invoice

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
cd daily-tools/tools/gstcalc
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
gstcalc --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py 1000 --rate 18` | add 18% GST to 1000 |
| `python src/main.py 1180 --rate 18 --mode remove` | find the base price of a gross amount |
| `python src/main.py 2500 --rate 12 --split` | show CGST and SGST |
| `python src/main.py 1000 --rate 18 --json` | JSON output |

## Command Examples

```bash
python src/main.py 1180 --rate 18 --mode remove --split
```

Reverse-calculates the base price and splits the tax.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | supported |
| Windows | supported (PowerShell or cmd) |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

****the total is a paisa off****

That is rounding, not a bug: each line is rounded half-up to two decimals. Round at the end for multi-line invoices.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Offline arithmetic. Nothing is sent anywhere.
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
