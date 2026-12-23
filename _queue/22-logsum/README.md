<p align="center"><img src="screenshots/preview.png" alt="logsum demo" width="820"></p>

# logsum

Summarise an SSH auth log: who failed, who got in, and who got in after failing.

![demo](screenshots/demo.gif)

## Introduction

Your server writes one line to `/var/log/auth.log` for every SSH login attempt.
That is the first file you open after an incident, and it is thousands of lines
of noise with three facts buried in it: which addresses failed, which accounts
they tried, and whether any of them eventually succeeded.

`logsum` prints exactly those three facts, in one screen, and flags the one line
that matters: an address that was let in after it had already failed.

No agent, no daemon, no network, no database. Point it at a log file, or pipe a
journal dump into it.

Category: **Cyber Security** &nbsp;|&nbsp; Difficulty: **medium** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- Failed logins counted per source address and per username
- Accepted logins listed per account, so a new one stands out
- Flags any address that got in **after** failing - the brute-force signal
- Repeat offenders listed separately, with a `--threshold` you control
- Understands `Failed password`, `Accepted publickey`, `Invalid user`, `maximum authentication attempts exceeded` and `pam_unix` lines
- IPv4 and IPv6, with the address normalised through `ipaddress`
- `--json` for a pipeline, text for a human
- Exit code 1 when something is suspicious, so a cron job can alert on it
- Reads a file lazily, one line at a time, and caps what it tracks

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
cd daily-tools/_queue/22-logsum
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
logsum --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py auth.log` | summarise a log file |
| `python src/main.py auth.log --top 10` | ten rows per table |
| `python src/main.py auth.log --threshold 3` | call an address a repeat offender after 3 failures |
| `python src/main.py auth.log --json` | machine-readable report |
| `sudo journalctl -u ssh --no-pager | python src/main.py` | read from stdin instead |

## Command Examples

```bash
python src/main.py auth.log
```

The default view: counts, top failures, accepted logins, and a `SUSPICIOUS` block if anyone got in after failing.

```bash
python src/main.py auth.log --json | jq .suspicious
```

Just the finding, for a script or an alert.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | not tested |
| Windows | not tested |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

**`logsum: no sshd events found`**

The file has no lines this tool recognises. On Debian and Ubuntu the log is `/var/log/auth.log`; on RHEL-family systems it is `/var/log/secure`; on systemd-only boxes use `journalctl -u ssh --no-pager > auth.log` first.

**`logsum: [Errno 13] Permission denied`**

`auth.log` is root-only on most distributions. Run the tool with `sudo`, or copy the file somewhere readable first.

**Everything shows as `unparsed`**

You may have pointed it at an nginx access log. That is `logscan`, not this tool.

**Exit code 1 but nothing looks wrong**

Exit 1 means the `SUSPICIOUS` table is non-empty: an address failed and then logged in. Check it before you dismiss it.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- The only file it opens is the log you name, read-only; it writes nothing
- No network access, no telemetry, no credentials, no environment reads
- Every log line is treated as untrusted text: lines over 4096 characters are skipped and counted, and the number of distinct addresses it tracks is capped
- Addresses are validated with `ipaddress`; a line with a junk address is counted, never guessed at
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
