<p align="center"><img src="screenshots/preview.png" alt="passgen demo" width="820"></p>

# passgen

Strong passwords and passphrases from secrets, with the real entropy shown.

![demo](screenshots/demo.gif)

## Introduction

Most password generator scripts reach for `random`, which is a Mersenne Twister:
watch 624 outputs and the rest is predictable. `passgen` uses `secrets`, makes
sure at least one character comes from every class you asked for, and prints the
entropy so you can see whether the result is actually strong.

The passphrase mode draws from a built-in list of 108 words, so each word adds
about 6.7 bits: six words is roughly 40 bits, fine against online guessing but
not a fortress. The tool prints that number rather than flattering it - use 12
words (about 81 bits) or a 24 character password for anything valuable.

Category: **Cyber Security** &nbsp;|&nbsp; Difficulty: **easy** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- passwords with a guaranteed mix of lower, upper, digit and symbol
- look-alike characters (I l 1 O 0 o) removed by default
- passphrase mode from a built-in word list
- entropy in bits with a plain verdict: weak, ok, strong, very strong
- `--no-entropy` for scripting, `--count N` for batches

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
cd daily-tools/tools/passgen
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
passgen --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py` | one 20 character password with its entropy |
| `python src/main.py -l 32 -n 5` | five passwords of 32 characters |
| `python src/main.py --phrase 6` | a six word passphrase |
| `python src/main.py --no-entropy` | only the secret |

## Command Examples

```bash
python src/main.py --length 24
```

A 24 character password and its entropy in bits.

```bash
python src/main.py --phrase 6 --separator .
```

A six word passphrase joined with dots.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | not tested |
| Windows | not tested |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

**A site rejects the password**

Use `--no-symbols`, or `--allow-ambiguous` if it refuses characters it cannot tell apart.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Uses `secrets`, which reads from the operating system CSPRNG.
- Never writes a password to disk and never sends it anywhere.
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
