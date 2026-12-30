# daily-tools

Small, genuinely useful open-source tools — **one new tool published every day at
09:00 IST**, enforced by the `schedule:` trigger in
[`daily-publish.yml`](.github/workflows/daily-publish.yml) (03:30 UTC). Every tool
solves a real annoyance, uses only the Python standard library, ships with tests
and a recorded demo, and is short enough to read in one sitting.

## Categories

| Category | What lives there |
| --- | --- |
| **Linux Tools** | system and server work: health, disk usage, processes |
| **Cyber Security** | defensive tooling: integrity, logs, passwords |
| **Networking** | URL and service checks |
| **Automation** | file and workflow automation |
| **Daily Utilities** | calculators and everyday productivity |
| **Developer Tools** | text, JSON and code helpers |
| **AI Tools** | local-first AI: text work and document search, no API key required |

## Tools

<!-- TOOLS:START -->
| # | Tool | What it does | Category | Difficulty | Added |
| --- | --- | --- | --- | --- | --- |
| 1 | [dirstat](tools/dirstat) | Find out where your disk space went, sorted, in one screen. | Linux Tools | easy | 2026-12-15 |
| 2 | [linuxhealth](tools/linuxhealth) | One screen, one command: is this Linux box healthy or not? | Linux Tools | medium | 2026-12-15 |
| 3 | [hashcheck](tools/hashcheck) | Create and verify sha256 manifests, in the format sha256sum already understands. | Cyber Security | medium | 2026-12-16 |
| 4 | [logscan](tools/logscan) | Summarise an nginx or Apache access log: top IPs, status codes, error rate. | Cyber Security | medium | 2026-12-16 |
| 5 | [passgen](tools/passgen) | Strong passwords and passphrases from secrets, with the real entropy shown. | Cyber Security | easy | 2026-12-17 |
| 6 | [renamer](tools/renamer) | Bulk rename files with a pattern: dry-run first, collision-safe, undo file included. | Automation | medium | 2026-12-17 |
| 7 | [agecalc](tools/agecalc) | Exact age in years, months and days, plus the next birthday countdown. | Daily Utilities | easy | 2026-12-18 |
| 8 | [urlcheck](tools/urlcheck) | Check a list of URLs, get status codes and response times, and a non-zero exit when one is down. | Networking | easy | 2026-12-18 |
| 9 | [emicalc](tools/emicalc) | Loan EMI, total interest and a year-by-year repayment summary. | Daily Utilities | easy | 2026-12-19 |
| 10 | [gstcalc](tools/gstcalc) | Add or remove GST, split into CGST and SGST, without opening a website. | Daily Utilities | easy | 2026-12-19 |
| 11 | [datacalc](tools/datacalc) | Work out how far your daily data allowance actually goes. | Daily Utilities | easy | 2026-12-20 |
| 12 | [unitconv](tools/unitconv) | Convert length, mass, temperature and data units from the terminal. | Daily Utilities | easy | 2026-12-20 |
| 13 | [textfmt](tools/textfmt) | Clean up pasted text: trim, dedupe, sort, collapse blanks, wrap, change case. | Developer Tools | easy | 2026-12-21 |
| 14 | [jsonfmt](tools/jsonfmt) | Format, minify and validate JSON, with the exact line and column when it breaks. | Developer Tools | easy | 2026-12-22 |
| 15 | [passaudit](tools/passaudit) | Score a password, and explain every point it lost. | Cyber Security | easy | 2026-12-23 |
| 16 | [subnet](tools/subnet) | IPv4 and IPv6 subnet calculator: mask, range, hosts, and splitting. | Networking | easy | 2026-12-24 |
| 17 | [dupfind](tools/dupfind) | Find duplicate files by content, and see how much space they waste. | Automation | medium | 2026-12-25 |
| 18 | [sslmon](tools/sslmon) | Certificate expiry, issuer and names for a host, with a warning threshold. | Cyber Security | medium | 2026-12-26 |
| 19 | [sitehealth](tools/sitehealth) | Status, redirect, response time and certificate health for a URL, in one screen. | Networking | medium | 2026-12-27 |
| 20 | [aitext](tools/aitext) | Summarise, rewrite or explain text with a model that runs on your machine. | AI Tools | medium | 2026-12-28 |
| 21 | [docask](tools/docask) | Ask questions about your own notes, offline: retrieval first, model optional. | AI Tools | medium | 2026-12-29 |
| 22 | [sitemap](tools/sitemap) | Validate a sitemap.xml: entry count, duplicates, bad URLs and broken dates. | Developer Tools | medium | 2026-12-30 |
<!-- TOOLS:END -->

## What every tool folder contains

```
tools/<tool-name>/
├── src/main.py              the tool
├── tests/test_main.py       tests, run with pytest
├── docs/usage.md            longer usage notes
├── screenshots/preview.png  still of the demo
├── screenshots/demo.gif     animated demo, from real output
├── README.md                intro, features, install, usage, troubleshooting
├── LICENSE                  MIT
├── CHANGELOG.md             keep-a-changelog history
├── CONTRIBUTING.md          how to send a patch
├── SECURITY.md              how to report a vulnerability
├── requirements.txt         dependencies (none, by design)
├── pyproject.toml           installable as a command
├── .gitignore
└── meta.json                name, category, difficulty, demo commands
```

GitHub only executes workflows stored in `.github/workflows/` at the repository
root, so CI lives there and covers every tool in one matrix
([`tools-ci.yml`](.github/workflows/tools-ci.yml)).

## Running a tool

Every folder is self-contained:

```bash
git clone https://github.com/ItsMeAbhishekRai/daily-tools.git
cd daily-tools/tools/linuxhealth
python src/main.py --help
```

Or install it:

```bash
pip install -e .
linuxhealth --help
```

## The demos are real

`screenshots/demo.gif` in each tool is generated, not drawn: the commands in that
tool's `meta.json` are executed, their output captured, and the result played back
frame by frame. If the tool breaks, the demo breaks with it.

```bash
python _scripts/demo.py tools/linuxhealth
```

## How publishing works

```
_queue/<nn>-<tool>/     tools waiting for their day
_scripts/publish.py     publishes the next queued tool, rebuilds the table above
_scripts/scaffold.py    writes a tool folder to the standard layout
_scripts/demo.py        renders screenshots/demo.gif and preview.png
.github/workflows/      CI for every tool, plus a manual publish workflow
```

`publish.py` takes the first queued tool that is not published yet and validates
it first: the folder layout, its `meta.json`, its own tests, a compile check and a
build in a throwaway copy. Only a candidate that passes all of that is moved into
`tools/` — atomically, with rollback — stamped with today's date, and added to the
table above. The workflow runs that validation in a read-only job and the publish
in a separate job, so a candidate's build code never runs with write access.

## Adding a tool

```bash
mkdir -p _queue/14-your-tool
# write src/main.py, tests/test_main.py, and a spec, then:
python -c "from _scripts.scaffold import write_tool; write_tool('_queue/14-your-tool', spec)"
```

`_scripts/scaffold.py` writes the README, CHANGELOG, CONTRIBUTING, SECURITY,
pyproject and the rest from one spec dict. See any existing tool for the shape.

## Backlog

[`_queue/BACKLOG.md`](_queue/BACKLOG.md) lists the tools planned next, grouped by
category, with a difficulty estimate.

## License

MIT — see [LICENSE](LICENSE).
