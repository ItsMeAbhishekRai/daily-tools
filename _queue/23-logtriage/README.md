<p align="center"><img src="screenshots/preview.png" alt="logtriage demo" width="820"></p>

# logtriage

Cluster log lines into templates and point at the unusual ones.

![demo](screenshots/demo.gif)

## Introduction

A log is mostly the same twenty messages repeated, with the numbers changed. The
line that matters is the one you have never seen before, and it is invisible in a
file where every line looks different.

`logtriage` reads the log the way a person skims it: it masks the parts that vary
on every line - timestamps, IP addresses, uuids, hex ids, numbers - so that lines
carrying the same message collapse into one **template**, then counts the
templates. What it reports is what stands out:

- **rare** - a template seen once, or at most `--rare-max` times: the one-off line
  that usually turns out to be the interesting one;
- **late** - a template that only starts appearing in the last stretch of the log
  and is still small: the new failure that has just begun. (A template that
  arrives late and then takes over the log is the new normal, not an anomaly.)

It is statistics, not a model. No API key, no network, no subprocess, nothing
uploaded: the file you name (or stdin) is the only thing it opens.

Read it as a triage aid, not an answer. Masking merges messages that differ only
in their numbers, so two genuinely different faults that share a wording will be
counted together - the sample lines under each template are there so you can
check.

Category: **Cyber Security** &nbsp;|&nbsp; Difficulty: **hard** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- Masks timestamps, IPv4 addresses, uuids, hex ids, emails and numbers to build one template per message
- Ranks the templates by count, with each template's share of the log and the line it first appeared on
- Flags **rare** templates (seen at most `--rare-max` times) and **late** templates (first seen in the last `--late-window` percent of a 20+ line log, and still small)
- Shows the real line number and text of up to two examples under every unusual template
- Reads a file or stdin, and streams it: nothing is held in memory but the templates
- Bounded by design: `--max-lines` caps the read and an over-long line is cut before it is masked
- Exit codes that mean something: 0 nothing unusual, 1 unusual templates found, 2 unreadable input
- `--json` for a pipeline, `--top N` to widen or narrow the ranking
- Standard library only - no model, no API key, no network, no subprocess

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
cd daily-tools/_queue/23-logtriage
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
logtriage --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py app.log` | triage one log file and print the report |
| `python src/main.py app.log --top 5` | show only the five most common templates |
| `python src/main.py app.log --rare-max 2` | treat a template seen twice as rare too |
| `python src/main.py app.log --late-window 20` | look for new templates in the last 20% of the log |
| `python src/main.py app.log --rare-max 0` | report only late templates, no rare ones |
| `python src/main.py app.log --max-lines 50000` | stop after 50,000 lines of a huge file |
| `python src/main.py app.log --json` | machine-readable output |
| `journalctl -u nginx | python src/main.py` | read from stdin instead of a file |

## Command Examples

```bash
python src/main.py app.log --top 4
```

The ranking first, then the templates that stand out. Exit code 1 here, because two templates appear once and two more only start at the end.

```bash
python src/main.py app.log --rare-max 2
```

`--rare-max 2` widens the rare rule, so a template seen twice is reported as unusual as well. This is the knob to turn when a log is noisy.

```bash
journalctl -u ssh | python src/main.py --json | jq '.unusual[].template'
```

Read from stdin and feed the JSON to `jq` when you want the templates in a script rather than on a screen.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | not tested |
| Windows | not tested |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

**Everything shows up as unusual**

A log where every line is genuinely different has no repeated template to compare against. Raise `--rare-max`, or raise `--max-lines` if the file is long enough that one-off lines are the tail of a bigger picture.

**The same message is split into several templates**

Something that varies is not masked yet - a hostname, a quoted string, a date in an unusual format. The masks are the `MASKS` list at the top of `src/logtriage_main.py`; the sample lines under a template show what differed.

**Two different faults are counted as one template**

Expected: lines that differ only in their numbers become one template. Read the sample lines under the template, or raise `--rare-max` to see the smaller templates individually.

**A big file takes a while**

The read stops at `--max-lines` (200,000 by default) and says so in the report. Lower it for a quick look at the head of the file.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Reads only the file you name, or stdin; it opens nothing else and writes nothing
- Makes no network calls, reads no credentials and starts no subprocess
- Every regex quantifier is bounded and a line is cut at 4096 characters before masking, so a hostile line cannot make the masks backtrack over it
- The read is bounded by `--max-lines`, so a huge file cannot exhaust memory
- Invalid UTF-8 is replaced, not raised: a binary file is reported, not crashed on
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
