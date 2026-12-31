<p align="center"><img src="screenshots/preview.png" alt="seoaudit demo" width="820"></p>

# seoaudit

Audit one page's on-page SEO basics: title, description, headings, alt text and size.

![demo](screenshots/demo.gif)

## Introduction

Most SEO problems are visible in the HTML before a crawler ever runs. This tool
reads one page - a URL, a local file or stdin - and lists what is missing: a
title that is absent or the wrong length, a meta description that gets cut off,
no `<h1>` or two of them, a heading level that jumps, images without alt text,
a missing viewport tag, a missing canonical link, or a page that is mostly
markup.

It makes one request for the page you name and follows no links from it. Every
size and time limit is a flag, so it is safe to run on a page you do not
control. Exit codes tell a script what happened: 0 clean, 1 problems found, 2
the page could not be read.

Category: **Developer Tools** &nbsp;|&nbsp; Difficulty: **medium** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- Checks the title, meta description, `<h1>`, heading order, alt text, viewport, charset and canonical
- Reads a URL, a local HTML file or stdin (`-`)
- One request only: links on the page are counted, never followed
- Refuses non-http(s) URLs and redirects to any other scheme
- Bounded by `--max-bytes` and `--timeout`, with the byte limit enforced while reading
- Exit codes that mean something: 0 clean, 1 problems found, 2 unreadable input
- `--json` for a pipeline, `--strict` to fail on warnings as well as errors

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
cd daily-tools/_queue/24-seoaudit
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
seoaudit --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py page.html` | audit a local HTML file |
| `python src/main.py https://example.com/` | fetch one page and audit it |
| `cat page.html | python src/main.py` | audit a page from stdin |
| `python src/main.py page.html --strict` | fail on warnings as well as errors |
| `python src/main.py page.html --json` | machine-readable report |

## Command Examples

```bash
python src/main.py https://example.com/
```

Prints the page summary, one line per finding, then the error, warning and info counts.

```bash
python src/main.py public/index.html --strict --json > seo-report.json
```

Exits 1 when a warning is present, so a build step can fail on it; the JSON file says which check fired.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | not tested |
| Windows | not tested |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

**`seoaudit: ...: HTTP 404`**

The URL returned an error status. Point it at the page that actually exists; a 404 page is not audited.

**`page declares ... bytes, over the ... limit`**

Raise `--max-bytes` if you really want to audit a large page. The default cap is 2 MB.

**The report says canonical `no` but the page has one**

The link tag must use `rel="canonical"`; other rel values are not counted.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- It fetches only the http(s) URL you pass, and refuses a redirect to any other scheme
- It reads at most `--max-bytes` (2 MB by default) and waits at most `--timeout` seconds (15 by default)
- It never follows the links it finds, and never writes a file
- It reads no credentials and sends none; the only header it sets is its own User-Agent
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
