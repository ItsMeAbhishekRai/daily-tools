"""logsum - what happened on this box's SSH service, in one screen.

Reads an OpenSSH ``auth.log`` (or a ``journalctl -u ssh`` dump saved to a file)
and answers the three questions an incident starts with: who failed, who got in,
and did anyone get in after failing.

Nothing leaves the machine. The only file it opens is the one you name, and it
reads it as text, one line at a time.
"""
from __future__ import annotations

import argparse
import ipaddress
import json
import re
import sys

# --- resource bounds -------------------------------------------------------
# A log is attacker-influenced input on a compromised box. Every limit below
# exists so a crafted file cannot exhaust memory or hang the tool.
MAX_LINE = 4096          # a longer line is not an auth.log line; skip and count it
MAX_KEYS = 20000         # distinct IPs / users tracked before new ones are dropped
MAX_TOP = 500            # --top ceiling
MAX_THRESHOLD = 100000   # --threshold ceiling
MAX_USERS_PER_IP = 5     # names kept per source IP

# --- event patterns --------------------------------------------------------
# Anchored, flat and free of nested quantifiers: no catastrophic backtracking.
FAILED = re.compile(
    r"Failed (?:password|publickey|none|keyboard-interactive/pam) for "
    r"(?:invalid user )?(?P<user>\S+) from (?P<ip>\S+) port \d+"
)
ACCEPTED = re.compile(
    r"Accepted (?:password|publickey|keyboard-interactive/pam) for "
    r"(?P<user>\S+) from (?P<ip>\S+) port \d+"
)
EXHAUSTED = re.compile(
    r"maximum authentication attempts exceeded for "
    r"(?:invalid user )?(?P<user>\S+) from (?P<ip>\S+)"
)
INVALID = re.compile(r"Invalid user (?P<user>\S+) from (?P<ip>\S+)")
PAM = re.compile(
    r"authentication failure;.*?rhost=(?P<ip>\S*).*?\buser=(?P<user>\S+)"
)
STAMP = re.compile(r"^(?P<stamp>[A-Z][a-z]{2} [ 0-9]\d \d{2}:\d{2}:\d{2})")

UNKNOWN_USER = "(unknown)"


class BoundedCounter:
    """A counter that stops growing at a limit and says how much it dropped.

    ``collections.Counter`` would let a log with a million distinct source
    addresses grow without bound; this one keeps the first ``limit`` keys and
    counts the rest in ``dropped``.
    """

    __slots__ = ("_data", "_limit", "dropped")

    def __init__(self, limit: int = MAX_KEYS):
        self._data = {}
        self._limit = limit
        self.dropped = 0

    def bump(self, key: str, amount: int = 1) -> None:
        if key in self._data:
            self._data[key] += amount
        elif len(self._data) < self._limit:
            self._data[key] = amount
        else:
            self.dropped += 1

    def top(self, count: int):
        """Highest counts first, ties broken by name so output is stable."""
        ranked = sorted(self._data.items(), key=lambda item: (-item[1], item[0]))
        return ranked[:count]

    def __len__(self) -> int:
        return len(self._data)

    def __contains__(self, key: str) -> bool:
        return key in self._data

    def __getitem__(self, key: str) -> int:
        return self._data[key]

    def keys(self):
        return self._data.keys()


def _ip(text: str) -> str:
    """The address as written, or "" when it is not an address at all.

    Normalising through ``ipaddress`` also strips junk a crafted log can put
    where the address belongs.
    """
    try:
        return str(ipaddress.ip_address(text.strip("[]")))
    except ValueError:
        return ""


def _event(line: str):
    """Return ``(kind, user, ip)`` for a security event, or ``None``.

    ``ip`` is "" when the line matched an event pattern but carried no valid
    address; the caller counts those separately instead of guessing.
    """
    found = ACCEPTED.search(line)
    if found:
        return ("accepted", found.group("user"), _ip(found.group("ip")))
    found = FAILED.search(line)
    if found:
        return ("failed", found.group("user"), _ip(found.group("ip")))
    found = EXHAUSTED.search(line)
    if found:
        return ("exhausted", found.group("user"), _ip(found.group("ip")))
    found = INVALID.search(line)
    if found:
        return ("invalid", found.group("user"), _ip(found.group("ip")))
    found = PAM.search(line)
    if found:
        return ("failed", found.group("user") or UNKNOWN_USER, _ip(found.group("ip")))
    return None


def _remember(table: dict, ip: str, user: str, limit: int) -> None:
    """Keep at most ``limit`` addresses, each with at most a few user names."""
    names = table.get(ip)
    if names is None:
        if len(table) >= limit:
            return
        names = table[ip] = []
    if user and user not in names and len(names) < MAX_USERS_PER_IP:
        names.append(user)


def scan(lines, top: int = 5, threshold: int = 5, limit: int = MAX_KEYS) -> dict:
    """Summarise auth-log lines. ``lines`` may be a string or any iterable of lines.

    An iterable is consumed lazily, so a multi-gigabyte log is never held in
    memory.
    """
    if isinstance(lines, str):
        lines = lines.splitlines()

    failed_ips = BoundedCounter(limit)
    failed_users = BoundedCounter(limit)
    invalid_users = BoundedCounter(limit)
    accepted_ips = BoundedCounter(limit)
    accepted_users = BoundedCounter(limit)

    first_fail = {}
    first_accept = {}
    users_per_ip = {}

    totals = {
        "lines": 0, "parsed": 0, "ignored": 0, "unparsed": 0, "oversized": 0,
        "bad_ip": 0, "failed": 0, "accepted": 0, "invalid": 0, "exhausted": 0,
    }
    first_seen = ""
    last_seen = ""

    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        totals["lines"] += 1
        if len(line) > MAX_LINE:
            totals["oversized"] += 1
            totals["unparsed"] += 1
            continue

        event = _event(line)
        if event is None:
            # sshd chatter with no security meaning is ignored, not counted as a
            # parse failure; anything else is genuinely not an auth log.
            if "sshd" in line:
                totals["ignored"] += 1
            else:
                totals["unparsed"] += 1
            continue

        kind, user, ip = event
        if not ip:
            totals["bad_ip"] += 1
            continue

        totals["parsed"] += 1
        stamp = STAMP.match(line)
        if stamp:
            if not first_seen:
                first_seen = stamp.group("stamp")
            last_seen = stamp.group("stamp")

        if kind == "accepted":
            totals["accepted"] += 1
            accepted_ips.bump(ip)
            accepted_users.bump(user)
            if ip not in first_accept and len(first_accept) < limit:
                first_accept[ip] = totals["parsed"]
        else:
            totals["failed"] += 1
            if kind == "invalid":
                totals["invalid"] += 1
                invalid_users.bump(user)
            if kind == "exhausted":
                totals["exhausted"] += 1
            failed_ips.bump(ip)
            failed_users.bump(user)
            if ip not in first_fail and len(first_fail) < limit:
                first_fail[ip] = totals["parsed"]
            _remember(users_per_ip, ip, user, limit)

    suspicious = []
    repeat = []
    for ip in sorted(set(failed_ips.keys()) | set(accepted_ips.keys())):
        fails = failed_ips[ip] if ip in failed_ips else 0
        wins = accepted_ips[ip] if ip in accepted_ips else 0
        if wins and fails:
            suspicious.append({
                "ip": ip,
                "failed": fails,
                "accepted": wins,
                "after_failure": first_accept.get(ip, 0) > first_fail.get(ip, 0),
                "users": list(users_per_ip.get(ip, [])),
            })
        elif fails >= threshold:
            repeat.append({
                "ip": ip,
                "failed": fails,
                "users": list(users_per_ip.get(ip, [])),
            })
    suspicious.sort(key=lambda item: (-item["failed"], item["ip"]))
    repeat.sort(key=lambda item: (-item["failed"], item["ip"]))

    counters = (failed_ips, failed_users, invalid_users, accepted_ips, accepted_users)
    capped = any(counter.dropped for counter in counters) or bool(
        len(first_fail) >= limit or len(first_accept) >= limit or len(users_per_ip) >= limit
    )

    return {
        "lines": totals["lines"],
        "parsed": totals["parsed"],
        "ignored": totals["ignored"],
        "unparsed": totals["unparsed"],
        "oversized": totals["oversized"],
        "bad_ip": totals["bad_ip"],
        "failed": totals["failed"],
        "accepted": totals["accepted"],
        "invalid": totals["invalid"],
        "exhausted": totals["exhausted"],
        "source_ips": len(failed_ips),
        "tracking_capped": capped,
        "first_seen": first_seen,
        "last_seen": last_seen,
        "top_failed_ips": failed_ips.top(top),
        "top_failed_users": failed_users.top(top),
        "top_invalid_users": invalid_users.top(top),
        "accepted_users": accepted_users.top(top),
        "suspicious": suspicious,
        "repeat_offenders": repeat,
    }


def _table(title: str, rows, render_row) -> list:
    if not rows:
        return []
    out = ["", title]
    out.extend("  " + render_row(row) for row in rows)
    return out


def render(report: dict) -> str:
    """The text report: a header, the counts, then the three tables that matter."""
    out = []
    span = ""
    if report["first_seen"]:
        span = "   {0} .. {1}".format(report["first_seen"], report["last_seen"])
    out.append("{0} lines, {1} sshd events, {2} ignored, {3} unparsed{4}".format(
        report["lines"], report["parsed"], report["ignored"], report["unparsed"], span))
    out.append("failed {0}   accepted {1}   invalid users {2}   source ips {3}".format(
        report["failed"], report["accepted"], report["invalid"], report["source_ips"]))
    if report["tracking_capped"]:
        out.append("note: more distinct addresses than this tool tracks; counts are a lower bound")

    out.extend(_table(
        "TOP FAILED SOURCE IPS", report["top_failed_ips"],
        lambda row: "{0:>7}  {1}".format(row[1], row[0])))
    out.extend(_table(
        "TOP FAILED USERS", report["top_failed_users"],
        lambda row: "{0:>7}  {1}".format(row[1], row[0])))
    out.extend(_table(
        "ACCEPTED LOGINS", report["accepted_users"],
        lambda row: "{0:>7}  {1}".format(row[1], row[0])))
    out.extend(_table(
        "SUSPICIOUS - got in after failing", report["suspicious"],
        lambda row: "!! {0}  {1} failed, {2} accepted{3}{4}".format(
            row["ip"], row["failed"], row["accepted"],
            "  (after the failure)" if row["after_failure"] else "",
            "  users: " + ", ".join(row["users"]) if row["users"] else "")))
    out.extend(_table(
        "REPEAT OFFENDERS - failed, never got in", report["repeat_offenders"],
        lambda row: "{0:>7}  {1}{2}".format(
            row["failed"], row["ip"],
            "  users: " + ", ".join(row["users"]) if row["users"] else "")))

    if not report["suspicious"] and not report["repeat_offenders"]:
        out.append("")
        out.append("nothing to flag: no repeat failures and no login after a failure")
    return "\n".join(out)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="logsum",
        description="Summarise an SSH auth log: failed logins by IP and user, "
                    "accepted logins, and anyone who got in after failing.",
    )
    parser.add_argument("logfile", nargs="?",
                        help="auth.log to read (default: stdin)")
    parser.add_argument("--top", type=int, default=5, metavar="N",
                        help="rows per table (default: 5)")
    parser.add_argument("--threshold", type=int, default=5, metavar="N",
                        help="failures before an IP counts as a repeat offender (default: 5)")
    parser.add_argument("--json", action="store_true", help="print JSON instead of text")
    parser.add_argument("--version", action="version", version="logsum 0.1.0")
    args = parser.parse_args(argv)

    if not 1 <= args.top <= MAX_TOP:
        print("logsum: --top must be between 1 and {0}".format(MAX_TOP), file=sys.stderr)
        return 2
    if not 1 <= args.threshold <= MAX_THRESHOLD:
        print("logsum: --threshold must be between 1 and {0}".format(MAX_THRESHOLD),
              file=sys.stderr)
        return 2

    if args.logfile:
        try:
            with open(args.logfile, "r", encoding="utf-8", errors="replace") as handle:
                report = scan(handle, args.top, args.threshold)
        except OSError as exc:
            print("logsum: {0}".format(exc), file=sys.stderr)
            return 2
    else:
        report = scan(sys.stdin, args.top, args.threshold)

    if report["parsed"] == 0:
        print("logsum: no sshd events found", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(render(report))
    return 1 if report["suspicious"] else 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
