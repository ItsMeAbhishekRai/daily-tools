# secaudit - usage

Server hardening checklist: sshd_config, open ports and world-writable files, scored in one screen.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py`

run all three checks with their defaults and print the checklist

### `python src/main.py --sshd-config PATH`

read a different sshd_config (default /etc/ssh/sshd_config)

### `python src/main.py --ports-file PATH`

read listening sockets from a file in /proc/net/tcp format instead of /proc

### `python src/main.py --scan-dir DIR`

add the world-writable scan for DIR (it is off unless you ask for it)

### `python src/main.py --json`

print the whole report as JSON, for a script or a dashboard

### `python src/main.py --fail-on low`

exit 1 on a finding at or above this severity (default: high, none to never fail)

### `python src/main.py --no-sshd --no-ports`

skip a check you do not care about

### `python src/main.py --max-entries 50000 --max-depth 8`

widen the bounds of the directory walk


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- sshd keeps the first value it sees for a keyword, and this tool follows the same rule, including `Include` and the drop-in files it names, in file order.
- When a directive is absent the OpenSSH default is reported instead: PermitRootLogin defaults to prohibit-password (Low), PasswordAuthentication to yes (Medium) and PermitEmptyPasswords to no (not reported).
- The socket check reads /proc/net/tcp and /proc/net/tcp6, or one file in the same format given with --ports-file. Both IPv4 and IPv6 listeners are decoded.
- A risky service bound to 127.0.0.1 or ::1 is reported one level lower, and a database, cache or search service that is loopback-only is not reported at all.
- The world-writable walk skips symlinks, skips /proc, /sys, /dev and /run at the filesystem root, and stops after --max-entries entries and --max-depth levels.
- A world-writable file whose name or parent directory marks it as configuration (authorized_keys, sudoers, cron.d, sshd_config, ...) is graded High rather than Medium, because rewriting it is a route to root.
- The hardening score starts at 100 and subtracts 25 for a Critical finding, 15 for High, 5 for Medium and 2 for Low, never going below 0.
- Exit code 0 means nothing at or above --fail-on was found, 1 means something was, and 2 means a path you named could not be read.
- The tool only reads: it runs no command, opens no socket, and writes no file.
