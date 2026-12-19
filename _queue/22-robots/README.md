<p align="center"><img src="screenshots/preview.png" alt="robots demo" width="820"></p>

# robots

Read a robots.txt the way a crawler does: what it blocks, what it gets wrong, and why.

![demo](screenshots/demo.gif)

## Introduction

Every site ships a `robots.txt`, and almost nobody checks what it actually says.
`robots` parses one per RFC 9309 - the real matching rules, not a regex guess -
reports the mistakes that quietly break crawling, and answers the only question
that matters for a given page: **may this crawler fetch it, and which line
decided that?**

It reads a local file or stdin. It never fetches anything, so it works on a
staging box, in CI, and on a file you copied off a server.

Category: **Developer Tools** &nbsp;|&nbsp; Difficulty: **medium** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- Parses `User-agent`, `Allow`, `Disallow`, `Crawl-delay` and `Sitemap` per RFC 9309, including `*` and `$` patterns and group merging
- Answers "is this path allowed for this crawler" with the exact rule and line number that decided it
- Finds the mistakes that break crawling: a `Disallow: /` that closes the site, rules before any `User-agent`, duplicate rules, patterns that can never match, unknown directives, a missing `Sitemap:`
- Accepts a path, a bare path or a full URL to test, and normalises all three
- `--json` for CI, and `--fail-on` to choose which finding severity fails the build
- Reads stdin, so `curl -s https://example.com/robots.txt | robots -` works without the tool touching the network
- No network calls, no dependencies, nothing written to disk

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
cd daily-tools/_queue/22-robots
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
robots --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py robots.txt` | summarise the file: groups, rules, sitemaps, findings |
| `python src/main.py robots.txt --test /admin/` | is /admin/ allowed for an unnamed crawler? |
| `python src/main.py robots.txt -a Googlebot -t /private/` | test as a specific crawler |
| `curl -s https://example.com/robots.txt | python src/main.py -` | read from stdin |
| `python src/main.py robots.txt --json --fail-on medium` | machine-readable report, fail on medium findings |

## Command Examples

```bash
python src/main.py robots.txt --test /admin/users --test /blog/hello
```

One line per path: `ALLOWED` or `BLOCKED`, the rule that matched and the line it came from, so a surprising answer can be traced straight back to the file.

```bash
python src/main.py robots.txt --agent Googlebot --json
```

The same report as JSON - groups, rules, findings and test results - for a CI job or a dashboard.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | supported |
| Windows | not tested |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

**A path says ALLOWED but the crawler is blocked**

Check the agent: a specific group replaces `User-agent: *` entirely. Run the same path with `-a Googlebot` and compare.

**Exit code 1 with no obvious problem**

Look at the `Findings` block. `--fail-on high` only fails on a whole-site block, so a 1 means either that or a blocked `--test` path.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- No network access: the tool never fetches a robots.txt, so there is no SSRF and no DNS lookup.
- Reads only the file or stdin you name, refuses directories and anything over 2 MiB, and writes nothing.
- Matching is a hand-written wildcard matcher, not a regular expression, so a rule cannot inject a regex or trigger catastrophic backtracking; wildcard runs are collapsed and the path is capped at 4,096 characters.
- No `eval`, no `exec`, no shell, no subprocess, no temporary files.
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
