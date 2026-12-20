<p align="center"><img src="screenshots/preview.png" alt="headers demo" width="820"></p>

# headers

Audit the HTTP security headers a site sends, score them, and see every point lost.

![demo](screenshots/demo.gif)

## Introduction

Security headers are the cheapest protection a site has, and the easiest to lose:
a proxy strips one, a framework upgrade drops another, and nothing looks broken.
This tool reads the headers a response actually carries and turns them into a
score you can watch over time.

It checks the policy itself, not just its presence. A CSP that allows
`'unsafe-inline'`, an HSTS header with `max-age=600`, a `Referrer-Policy` of
`unsafe-url` and a cookie with `SameSite=None` and no `Secure` are all worse than
they look at a glance, and each one is reported with the reason it costs points.

Two ways in: give it a URL and it fetches only the headers, or give it a saved
header block (`curl -sSI https://example.com > headers.txt`) and audit that - the
second form runs offline, in CI, and against a staging host you cannot reach from
here. Cookie values are never read out loud, only their names and flags.

Category: **Cyber Security** &nbsp;|&nbsp; Difficulty: **easy** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- Scores eleven header rules out of 100, with a letter grade
- Explains every point lost, in the report and in `--json`
- Reads the CSP itself: `unsafe-inline`, `unsafe-eval`, `*`, `data:`, missing `object-src`, report-only
- Checks HSTS max-age against the 180-day minimum, `includeSubDomains` and `preload`
- Audits every `Set-Cookie` for `Secure`, `HttpOnly` and `SameSite` - names only, never values
- Detects version banners: `Server`, `X-Powered-By`, `X-AspNet-Version`, `X-Generator`
- Fetches headers only, never the body; follows redirects to http(s) only, bounded
- Audits a saved header block from a file or stdin, with no network at all
- `--fail-under` turns the score into a CI gate; `--json` feeds a dashboard
- Standard library only, no dependencies, no telemetry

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
cd daily-tools/_queue/22-headers
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
headers --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py https://example.com` | fetch the headers of a URL and score them |
| `python src/main.py saved-headers.txt` | audit a header block saved with curl -sSI |
| `cat saved-headers.txt | python src/main.py` | read the header block from stdin |
| `python src/main.py https://example.com --json` | machine-readable report |
| `python src/main.py https://example.com --fail-under 90` | exit 1 below 90, for CI |
| `python src/main.py https://example.com --timeout 5 --max-redirects 3` | tighten the network bounds |

## Command Examples

```bash
python src/main.py saved-headers.txt
```

One line per rule, the reason for every rule that lost points, then the score.

```bash
python src/main.py https://example.com --json | jq '.checks[] | select(.level != "pass")'
```

The failing rules only, for a script.

```bash
python src/main.py https://staging.example.com --fail-under 90
```

Exit 1 when the staging site drops a header, so a deploy cannot quietly remove one.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | not tested |
| Windows | not tested |
| Termux (Android) | not tested |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

**headers: refusing a redirect to 'file://...'**

A server sent a `Location` this tool will not follow. Only http and https are followed, because a redirect to another scheme is how an audit tool gets pointed at a local file.

**headers: could not reach https://...: [Errno -2] Name or service not known**

The host does not resolve, or the network blocks it. Save the headers on a machine that can reach it (`curl -sSI https://host > headers.txt`) and audit the file here.

**Every check is SKIP or the score looks too generous**

HSTS is skipped for an `http://` URL - a plain-http response cannot set it - and the cookie rule is skipped when the response sets no cookie. Both are removed from the denominator instead of being scored as passes.

**The score is lower than another scanner says**

This tool scores eleven fixed rules with fixed weights and no bonus points. Another scanner weights differently. Read the per-rule lines: they say what was missing.

**headers: larger than 256 KB**

The input is a document, not a header block. Pass the output of `curl -sSI`, not `curl -s`.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Reads only the URL or file you name, and writes nothing
- Fetches headers only: the response body is never read
- Follows redirects to http and https only, bounded by `--max-redirects`
- Refuses a URL with credentials in it, so nothing secret ends up in a log or a report
- Prints cookie names and flags, never cookie values
- Strips control characters from anything it prints and caps each value at 200
  characters, so a hostile header cannot rewrite your terminal or flood the report
- Reads at most 256 KB of input, and stops at the first blank line that is not a new status line
- Starts no subprocess, runs no shell and evaluates no input
- The only network calls are the ones you ask for with a URL argument
- The tool talks to the network only when you pass it a URL; a saved header
  file is audited with no network at all
- No telemetry, no analytics, no tracking
- This tool needs no credentials: it reads no API keys and sends no cookies

## License

MIT - see [LICENSE](LICENSE).

## Author / Credits

Built by [Abhishek Rai](https://github.com/ItsMeAbhishekRai) as part of
[daily-tools](https://github.com/ItsMeAbhishekRai/daily-tools) - one new tool
every day.

Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md) and
[SECURITY.md](SECURITY.md).
