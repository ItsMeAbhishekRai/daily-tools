<p align="center"><img src="screenshots/preview.png" alt="passaudit demo" width="820"></p>

# passaudit

Score a password, and explain every point it lost.

![demo](screenshots/demo.gif)

## Introduction

Most "password strength" meters say "strong" and tell you nothing. `passaudit`
scores a password from 0 to 4 and then says why: too short, a dictionary word, a
keyboard run, a character repeated, only lowercase letters.

It also prints the entropy in bits, which is the number that actually matters:
the guesses an attacker has to make.

Category: **Cyber Security** &nbsp;|&nbsp; Difficulty: **easy** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- score 0 to 4 with a plain verdict: very weak to very strong
- explains every point lost, and what to change
- entropy in bits, computed from the character set actually used
- detects common passwords, keyboard runs, alphabet runs and repeats
- reads from stdin with `--stdin`, so the password stays out of shell history
- exit code 1 for a weak password, so it works as a check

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
cd daily-tools/_queue/14-passaudit
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
passaudit --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py --allow-argv 'hunter2'` | score one password |
| `python src/main.py --stdin < /dev/tty` | type it without leaving a trace |
| `python src/main.py --allow-argv 'Tr0ub4dor&3' --json` | JSON output |

## Command Examples

```bash
python src/main.py --allow-argv password
```

The weakest case: common password, score 0, with the reason.

```bash
python src/main.py --allow-argv 'v7Kq2!mZx9#Lp4Rt'
```

A random 16 character password: very strong.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | not tested |
| Windows | not tested |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

****score is lower than another site gave****

That site probably only counted length and character classes. This one also penalises dictionary words and keyboard runs.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Runs entirely offline; the password is never hashed, stored or sent.
- Use `--stdin` to keep it out of your shell history.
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
