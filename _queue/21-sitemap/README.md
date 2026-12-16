<p align="center"><img src="screenshots/preview.png" alt="sitemap demo" width="820"></p>

# sitemap

Validate a sitemap.xml: entry count, duplicates, bad URLs and broken dates.

![demo](screenshots/demo.gif)

## Introduction

A sitemap that is half wrong does not fail loudly - search engines quietly drop
the entries they cannot read, and you find out weeks later from a flat traffic
graph. This tool reads the file the way a crawler does and tells you, entry by
entry, what will be ignored and why.

It checks the parts of the sitemaps.org protocol that actually break in practice:
a missing or relative `<loc>`, an unsupported scheme, the same URL submitted
twice, a `<lastmod>` that is not a real date, a `<changefreq>` or `<priority>`
outside its allowed values, elements that do not belong in a sitemap, and the
50,000-entry and 50 MB limits. It reads sitemap indexes too.

It never fetches anything. The file you name is the only thing it opens, and it
refuses a document that declares a DTD, which is how XML entity-expansion attacks
arrive.

Category: **Developer Tools** &nbsp;|&nbsp; Difficulty: **medium** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- Validates `<urlset>` and `<sitemapindex>` documents, namespaced or not
- Reports every entry with a bad or missing `<loc>`, relative URLs and wrong schemes
- Finds duplicate URLs and tells you which entry came first
- Checks `<lastmod>` against the W3C datetime form, including impossible dates
- Validates `<changefreq>` and `<priority>` against the protocol's allowed values
- Enforces the 50,000-entry and 50 MB limits the protocol sets
- Refuses a document that declares a DTD, so entity expansion cannot run
- Exit codes that mean something: 0 clean, 1 problems found, 2 unreadable input
- `--json` for a pipeline, `--strict` to fail on warnings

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
cd daily-tools/_queue/21-sitemap
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
sitemap --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py sitemap.xml` | check one sitemap and print a report |
| `python src/main.py sitemap-index.xml` | check a sitemap index |
| `python src/main.py sitemap.xml --strict` | fail on warnings as well as errors |
| `python src/main.py sitemap.xml --json` | machine-readable output |
| `cat sitemap.xml | python src/main.py` | read from stdin |

## Command Examples

```bash
python src/main.py sitemap.xml
```

A clean file prints the summary and exits 0.

```bash
python src/main.py broken.xml
```

Each problem is printed with the entry number it came from, and the exit code is 1.

```bash
python src/main.py sitemap.xml --json | jq .errors
```

Feed the problems to another program.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported - tested on Debian 12, Python 3.12 |
| macOS | not tested |
| Windows | not tested |
| Termux (Android) | not tested |

There is no platform-specific code: the tool reads one file, parses it with the
standard library and prints a report, so the only thing that decides whether it
runs is the Python version (3.10 or newer). The rows above say what has actually
been run, not what should work.

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

**sitemap: refused - the document declares a DTD**

A sitemap never needs a `<!DOCTYPE>`. Something is generating the file wrong, or it is not a sitemap at all. Remove the declaration; this tool will not parse a document that can expand entities.

**Exit code 2 with 'not well-formed XML'**

The file is not valid XML. Check for an unescaped `&` in a URL - it must be written `&amp;`.

**Every entry is reported as a duplicate**

The same `<loc>` really does appear more than once, usually because two sections of a site generator both emit the home page.

**Warnings about 2 different hosts**

A sitemap may only list URLs for hosts you have verified. Split the file per host, or confirm both properties.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Reads only the file you name, or stdin; it opens nothing else and writes nothing
- Refuses any document that declares a DTD or an entity, which blocks XXE and entity-expansion attacks
- Reads at most 50 MB + 1 byte, so a huge file cannot exhaust memory
- Makes no network calls, reads no credentials and starts no subprocess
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
