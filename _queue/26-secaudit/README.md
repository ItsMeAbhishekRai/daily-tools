<p align="center"><img src="screenshots/preview.png" alt="secaudit demo" width="820"></p>

# secaudit

Server hardening checklist: sshd_config, open ports and world-writable files, scored in one screen.

![demo](screenshots/demo.gif)

## Introduction

Most servers are not broken, they are just a little too friendly. `secaudit` reads
three things a hardening checklist always starts with - the SSH configuration, the
TCP sockets that are listening, and the files any user can write - and turns them
into one scored list of findings.

Every finding names the file and line it came from, says what it costs you, and
gives the one command or directive that fixes it. Nothing is changed, nothing is
sent anywhere, and no check needs root: it only opens files for reading.

Category: **Cyber Security** &nbsp;|&nbsp; Difficulty: **hard** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- Reads sshd_config the way sshd does: first value wins, Include and drop-ins followed in order
- Flags PermitRootLogin, PasswordAuthentication, PermitEmptyPasswords, X11Forwarding, MaxAuthTries, Protocol 1, PubkeyAuthentication no, and a world-writable config
- Reports the OpenSSH defaults when a directive is simply absent, so silence is not mistaken for safe
- Parses listening TCP sockets from /proc/net/tcp and /proc/net/tcp6 (IPv4 and IPv6), or from a file in the same format
- Calls out risky listeners - telnet, FTP, rsh, the Docker API, exposed MySQL, PostgreSQL, Redis, MongoDB, memcached, VNC, RDP - and downgrades the ones bound to loopback
- Walks one directory for world-writable files and directories, bounded by entries and depth, never following symlinks
- Raises a world-writable authorized_keys, sudoers or cron entry to High, because that is a route to root
- A 0-100 hardening score, a per-severity count, and an exit code you can use in a cron job or CI step
- Text or JSON output; every finding carries a code, a location, a consequence and a fix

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
cd daily-tools/_queue/26-secaudit
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
secaudit --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py` | run all three checks with their defaults and print the checklist |
| `python src/main.py --sshd-config PATH` | read a different sshd_config (default /etc/ssh/sshd_config) |
| `python src/main.py --ports-file PATH` | read listening sockets from a file in /proc/net/tcp format instead of /proc |
| `python src/main.py --scan-dir DIR` | add the world-writable scan for DIR (it is off unless you ask for it) |
| `python src/main.py --json` | print the whole report as JSON, for a script or a dashboard |
| `python src/main.py --fail-on low` | exit 1 on a finding at or above this severity (default: high, none to never fail) |
| `python src/main.py --no-sshd --no-ports` | skip a check you do not care about |
| `python src/main.py --max-entries 50000 --max-depth 8` | widen the bounds of the directory walk |

## Command Examples

```bash
python src/main.py --scan-dir /etc --max-depth 4
```

Check the SSH config and the sockets, plus every world-writable file under /etc.

```bash
python src/main.py --sshd-config ./sshd_config --ports-file ./tcp --scan-dir ./srv
```

Run it against fixtures or a copy of another machine's config - nothing has to be live.

```bash
python src/main.py --json --fail-on high > secaudit.json || echo "hardening findings"
```

In a cron job or a CI step: the exit code is 1 when something at or above the threshold is found.

```bash
python src/main.py --no-sshd --no-ports --scan-dir /srv
```

Only the permissions check, on one directory.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | not tested |
| Windows | not tested |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in `.github/workflows/` at the root of a repo, so this tool is covered by [`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow inside its own folder.

## Troubleshooting

****It says /proc/net/tcp is missing****

That is macOS, a BSD or a container without /proc. Pass `--ports-file` with a saved `/proc/net/tcp` listing, or `--no-ports` to skip the check.

****The SSH check is skipped****

There is no `/etc/ssh/sshd_config` on this machine (common on containers and desktops). Pass `--sshd-config` with the file you want checked, or `--no-sshd` to silence the note.

****The directory walk stops early****

It is bounded on purpose: `--max-entries` (default 20000) and `--max-depth` (default 6). Raise both for a big tree, or scan a narrower directory.

****It reports nothing under /tmp****

A sticky, world-writable directory such as /tmp is normal and is skipped. Only a world-writable directory without the sticky bit is a finding.

****It needs root for some paths****

It does not need root - it simply notes how many paths it could not read. Run it as your user first; a privileged run shows more of the tree.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- It only opens files for reading - the sshd_config you name, the socket listing, and the directory you ask it to walk - and it never writes, deletes or changes permissions.
- It never runs a command: no shell, no subprocess, no eval.
- It makes no network call and reads no credentials, key material or password hashes; it looks at file names and permission bits, never at the contents of a scanned file.
- Every read is bounded: at most 256 KiB per configuration file, at most 32 included files, and a directory walk capped by --max-entries and --max-depth.
- Symlinks are never followed during the walk, so a link planted in a scanned directory cannot pull the check outside it.
- Output contains file paths and permission problems only - no file contents, so a report is safe to paste into a ticket.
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
