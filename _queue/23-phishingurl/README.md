<p align="center"><img src="screenshots/preview.png" alt="phishingurl demo" width="820"></p>

# phishingurl

Score a URL for phishing signals, offline, and explain every point.

![demo](screenshots/demo.gif)

## Introduction

A link that arrives by SMS or email is a guess: is that really your bank, or a
look-alike? This tool reads the URL itself and scores it from 0 to 100, and
every point it adds is printed with the reason, so you can judge the link
yourself instead of trusting a black box.

It looks for the tricks that actually appear in phishing: the host hidden after
an `@`, a backslash that browsers turn into `/`, a percent-encoded or punycode
host, an IP address where a name should be, a brand name that is not on the
brand's own domain, a chain of subdomains, an abused TLD, a port nobody serves a
website on, phishing words in the path, a redirect link in the query string and
a direct `.exe` or `.zip` download.

Nothing is fetched and nothing is looked up: no DNS, no HTTP, no file written.
The URL you are checking never learns that it was checked.

Category: **Cyber Security** &nbsp;|&nbsp; Difficulty: **medium** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- Scores a URL from 0 to 100 and names the risk band: none, low, medium or high
- Explains every point: each signal is printed with the points it added and why
- Catches userinfo tricks (`paypal.com@evil.ru`), backslashes, percent-encoded hosts and punycode
- Flags IP-address hosts, non-standard ports, deep subdomain chains, hyphen-heavy and long host names
- A brand is only safe on its own domain: `paypal.com.account-verify.tk` is not paypal.com
- Warns on abused TLDs, phishing keywords, long URLs, redirect links and `.exe`/`.zip` downloads
- Never fetches anything: no DNS, no HTTP, no subprocess, no file written
- `--json` for a pipeline, `--from-file` for a list, stdin when piped, `--fail-over N` for CI
- Exit codes that mean something: 0 clean, 1 a URL reached `--fail-over`, 2 bad input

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
cd daily-tools/_queue/23-phishingurl
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
phishingurl --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py https://example.com/login` | score one URL and read the reasons |
| `python src/main.py --from-file urls.txt` | score a list, one URL per line |
| `cat urls.txt | python src/main.py` | read the list from stdin |
| `python src/main.py https://example.tk/login --json` | machine-readable output |
| `python src/main.py --fail-over 60 https://example.tk/login` | exit 1 when a URL scores 60 or more |

## Command Examples

```bash
python src/main.py https://www.example.com/pricing
```

A clean URL scores 0 and prints `no signals`.

```bash
python src/main.py http://paypal.com.account-verify.tk/login
```

Each signal is printed with the points it added and the reason it was added.

```bash
python src/main.py --json --from-file urls.txt | jq '.results[].score'
```

Scores for a whole list, ready for another program.

```bash
python src/main.py --fail-over 60 https://example.tk/login; echo "exit: $?"
```

In a script: exit 1 means at least one URL reached the threshold.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | not tested |
| Windows | not tested |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

****A legitimate URL scored 40 or more****

The score is a sum of signals, not a verdict. Read the reasons: a long marketing URL with `account` in it collects points without being phishing. Nothing is fetched, so the score only reflects the text.

****The brand check missed paypalverify.xyz****

Brands are matched as whole tokens separated by `.`, `-` or `_`. `paypal-verify.xyz` is caught, `paypalverify.xyz` is not; the keyword and TLD rules still score it.

****Every entry is skipped: no host in the URL****

Pass a full URL, or a bare `example.com/path`, which is read as `http://`. `https:///path` has no host and cannot be scored.

****Exit code 2****

A URL could not be read (empty, over 2048 characters, no host) or the input was larger than 1 MiB. The skipped lines say which.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- Reads only the URLs you pass, the file you name with --from-file, or stdin; it opens nothing else and writes nothing
- Makes no network calls: no DNS lookup and no HTTP request, so the site you are checking never learns it was checked
- Control characters in a URL are escaped before printing, so a hostile link cannot rewrite your terminal
- Reads at most 1 MiB of input and scores at most 5000 URLs per run, so a huge list cannot exhaust memory
- No eval, no exec, no subprocess and no credentials: the tool reads no API key and no config file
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
