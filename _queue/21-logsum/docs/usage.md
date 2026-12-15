# logsum — usage notes

`logsum` reads an sshd `auth.log` and answers three questions: how many logins
failed, who was trying, and whether any address that failed later got in.

## Reading a file or a pipe

```bash
python src/main.py /var/log/auth.log
journalctl -u ssh --no-pager | python src/main.py
```

It streams the input line by line, so a multi-gigabyte log costs a few megabytes
of memory rather than a few gigabytes.

## What it counts

| Line shape | Counted as |
|---|---|
| `Failed password for root from 203.0.113.7 port …` | a failed login |
| `Failed password for invalid user admin from …` | a failed login, username `admin` |
| `Invalid user oracle from …` | a username probe, not a failed login |
| `Accepted password for deploy from …` | a successful login |
| `Accepted publickey for root from …` | a successful login |

Addresses are taken as-is, so IPv6 addresses and hostnames are counted rather
than dropped.

## The signal worth acting on

An address that failed and then succeeded is listed under
`FAILED, THEN SUCCEEDED - LOOK AT THESE`. That is the one output that usually
means someone got in, and it is why the tool exists.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | the log is quiet: under the threshold, and no address failed then succeeded |
| 1 | suspicious: at least `--threshold` failures (default 10), a success after a failure, or at least `--threshold` distinct usernames tried |
| 2 | bad arguments, an unreadable file, or input with no sshd lines |

## Options

| Option | Default | What it does |
|---|---|---|
| `--top N` | 5 | rows in each table |
| `--threshold N` | 10 | failed logins before the log is called suspicious |
| `--json` | off | machine-readable output, including `state` and `reasons` |

## Notes

- Sizes and counts are what the log says. Nothing here is inferred from a
  timestamp, and no attempt is made to correlate sessions across reboots.
- Only sshd lines are parsed. `sudo`, `cron` and PAM lines are counted as
  unparsed, which the header shows so the number is never silently wrong.
