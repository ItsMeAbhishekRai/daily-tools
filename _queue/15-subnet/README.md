<p align="center"><img src="screenshots/preview.png" alt="subnet demo" width="820"></p>

# subnet

IPv4 and IPv6 subnet calculator: mask, range, hosts, and splitting.

![demo](screenshots/demo.gif)

## Introduction

Working out the network address, broadcast, usable range and host count by hand
is where subnetting mistakes come from. `subnet` prints all of it for any CIDR,
for IPv4 and IPv6, and can split a network into N equal subnets.

It uses Python's `ipaddress` module, so the arithmetic is not reimplemented.

Category: **Networking** &nbsp;|&nbsp; Difficulty: **easy** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- network address, netmask, wildcard, broadcast
- usable host count and the first and last usable address
- private and global flags
- IPv6 supported, with the address count shown in full
- `--split N` divides a network into N equal subnets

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
cd daily-tools/tools/subnet
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
subnet --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py 192.168.1.10/24` | everything about one network |
| `python src/main.py 10.0.0.0/8 --split 4` | divide it into four |
| `python src/main.py 2001:db8::/32` | IPv6 |

## Command Examples

```bash
python src/main.py 192.168.1.10/24
```

Mask, broadcast, host range and host count for a /24.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | supported |
| Windows | supported (PowerShell or cmd) |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

****host count looks wrong for /31****

A /31 point-to-point link has two usable addresses, not zero. The tool reports it that way.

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
