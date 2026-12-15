<p align="center"><img src="screenshots/preview.png" alt="unitconv demo" width="820"></p>

# unitconv

Convert length, mass, temperature and data units from the terminal.

![demo](screenshots/demo.gif)

## Introduction

Unit converters online are full of ads and wrong answers for data units. This one
converts length, mass, temperature, data size and time, prints the conversion
factor it used, and lists every unit it knows.

Data units are honest about the difference: `KB` is 1000 bytes and `KiB` is 1024.

Category: **Daily Utilities** &nbsp;|&nbsp; Difficulty: **easy** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- length, mass, temperature, data and time conversions
- prints the factor used, so the answer is checkable
- `--list` shows every unit per category
- KB and KiB kept distinct, as they should be
- no network, no ads, no tracking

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
cd daily-tools/tools/unitconv
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
unitconv --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py 5 km mi` | length |
| `python src/main.py 37 c f` | temperature |
| `python src/main.py 1.5 GB MiB` | data, with the binary units kept separate |
| `python src/main.py --list` | every supported unit |

## Command Examples

```bash
python src/main.py 5 km mi
```

Miles for 5 kilometres, with the factor.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | supported |
| Windows | supported (PowerShell or cmd) |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

****unknown unit****

Run `--list` and use the short name shown there, e.g. `km`, not `kilometre`.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Pure arithmetic, fully offline.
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
