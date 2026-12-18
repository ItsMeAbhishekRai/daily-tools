<p align="center"><img src="screenshots/preview.png" alt="qrgen demo" width="820"></p>

# qrgen

Generate a QR code as a PNG file or as terminal blocks, with no dependencies.

![demo](screenshots/demo.gif)

## Introduction

Every other way to make a QR code pulls in an imaging library or calls a website
that sees your text. A QR code is arithmetic - Reed-Solomon over GF(256), a bit
stream, a fixed layout and eight masks - so `qrgen` implements the standard
itself and needs nothing but Python.

Give it a URL, a Wi-Fi password, a phone number or any short text and it either
writes a PNG or prints blocks you can scan straight off the terminal. Versions
1-40 and all four error correction levels are supported, so the code is always
the smallest one that fits.

Category: **Daily Utilities** &nbsp;|&nbsp; Difficulty: **medium** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- versions 1-40 and error correction levels L, M, Q and H
- numeric, alphanumeric and byte (UTF-8) modes, chosen automatically for the
  smallest code
- terminal output in Unicode half blocks, or `##` with `--ascii`
- PNG output with `--output`, any scale, and the standard 4-module quiet zone
- automatic mask selection using the standard's four penalty rules
- `--json` for scripts, `--mode` and `--mask` when you need to force a choice
- a summary line: version, level, mask, mode and module count
- no dependencies, no network, no API key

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
cd daily-tools/_queue/22-qrgen
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
qrgen --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py "HELLO WORLD"` | print the code as terminal blocks |
| `python src/main.py https://example.com -o code.png` | write a PNG |
| `python src/main.py -f wifi.txt -e Q` | encode a file, at level Q |
| `python src/main.py "HI" --ascii` | draw with `##` instead of half blocks |
| `python src/main.py "HI" -o hi.png -s 12 -b 4` | 12 pixels per module |
| `python src/main.py "HI" --json --quiet` | machine-readable summary |

## Command Examples

```bash
python src/main.py "https://github.com/ItsMeAbhishekRai/daily-tools" -o repo.png -s 10
```

A bigger PNG for printing. At level M a link like this fits version 4, so the
image is 410x410 pixels with the quiet zone included.

```bash
python src/main.py -f wifi.txt -e H -o wifi.png
```

Level H recovers about 30% of the code, which is what you want for a sticker
that will get scratched. `wifi.txt` holds a `WIFI:T:WPA;S:...;P:...;;` string,
which phones recognise as a network to join.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | not tested |
| Windows | not tested |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

**The blocks look like tall rectangles**

Your terminal font is not square. A half block is one character wide and half a
line tall, so the code is square only in a monospace font with the usual 1:2
cell. Use `--ascii`, which draws two characters per module, if the font is
odd - and remember a QR code is read by a camera, not by eye, so the aspect
ratio of the drawing does not matter for scanning.

**`qrgen: data is too long`**

The payload is bigger than the largest code holds at that error correction
level: 2953 bytes at level L, 2331 at M, 1663 at Q and 1273 at H. Lower `--ecc`
or shorten the text.

**The scanner will not read the screen**

Print the PNG instead of photographing a terminal: `-o code.png -s 10` gives
sharp modules, and keep the quiet zone (`--border 4`, the default).

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Encodes only the text you give it. No network calls, no telemetry, no clock
  or randomness in the output - the same input always produces the same bytes.
- Writes exactly one file, the path you pass to `--output`, and nothing else.
- Reads at most 64 KiB from `--file` or stdin, and refuses to build an image
  larger than 4096x4096 pixels, so a mistyped `--scale` cannot fill a disk.
- No credentials are read or needed. If you encode a password or a Wi-Fi key,
  it is in the code you asked for - treat the PNG like the password itself.

## License

MIT - see [LICENSE](LICENSE).

## Author / Credits

Built by [Abhishek Rai](https://github.com/ItsMeAbhishekRai) as part of
[daily-tools](https://github.com/ItsMeAbhishekRai/daily-tools) - one new tool
every day.

Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md) and
[SECURITY.md](SECURITY.md).
