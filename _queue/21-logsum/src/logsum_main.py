"""logsum - what does your auth.log say about break-in attempts?

Reads an sshd auth.log (file or stdin) and reports the failed logins, the
addresses behind them, the usernames being tried, and any address that failed
and then succeeded - the one signal that deserves a human look.

Standard library only. It streams the input, so a multi-gigabyte log is fine.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, OrderedDict

__version__ = "0.1.0"

# sshd writes these three shapes. The address field is deliberately \S+ so that
# IPv6 and hostnames are counted rather than silently dropped.
FAILED = re.compile(r"Failed \S+ for (?:invalid user )?(\S+) from (\S+)")
ACCEPTED = re.compile(r"Accepted \S+ for (\S+) from (\S+)")
INVALID = re.compile(r"Invalid user (\S+) from (\S+)")

DEFAULT_THRESHOLD = 10


def scan(lines, top: int = 5) -> dict:
    """Summarise sshd lines. ``lines`` may be a file object, a list or a string."""
    if isinstance(lines, str):
        lines = lines.splitlines()

    total = 0
    parsed = 0
    failed = 0
    accepted = 0
    failed_users = Counter()
    failed_ips = Counter()
    accepted_users = Counter()
    accepted_ips = Counter()
    invalid_users = Counter()
    first_failure = OrderedDict()
    success_after_failure = []

    for line in lines:
        line = line.strip()
        if not line:
            continue
        total += 1

        match = FAILED.search(line)
        if match:
            user, address = match.group(1), match.group(2)
            failed += 1
            failed_users[user] += 1
            failed_ips[address] += 1
            first_failure.setdefault(address, user)
            parsed += 1
            continue

        match = ACCEPTED.search(line)
        if match:
            user, address = match.group(1), match.group(2)
            accepted += 1
            accepted_users[user] += 1
            accepted_ips[address] += 1
            if address in failed_ips:
                success_after_failure.append(
                    {"address": address, "user": user,
                     "failed_before": failed_ips[address]}
                )
            parsed += 1
            continue

        match = INVALID.search(line)
        if match:
            user, address = match.group(1), match.group(2)
            invalid_users[user] += 1
            # An "Invalid user" line is a probe, not a failed attempt, so it must
            # not create a zero-count entry in failed_ips.
            parsed += 1
            continue

    return {
        "tool": "logsum",
        "version": __version__,
        "lines": total,
        "parsed": parsed,
        "unparsed": total - parsed,
        "failed": failed,
        "accepted": accepted,
        "unique_failed_ips": len(failed_ips),
        "unique_failed_users": len(failed_users),
        "top_ips": failed_ips.most_common(top),
        "top_users": failed_users.most_common(top),
        "invalid_users": invalid_users.most_common(top),
        "accepted_users": accepted_users.most_common(top),
        "success_after_failure": success_after_failure[:top],
    }


def verdict(report: dict, threshold: int = DEFAULT_THRESHOLD) -> tuple:
    """Return (state, reasons). Suspicious is a finding, not a crash."""
    reasons = []
    if report["failed"] >= threshold:
        reasons.append("{0} failed logins (threshold {1})".format(report["failed"], threshold))
    if report["success_after_failure"]:
        reasons.append("{0} address(es) failed and then logged in".format(
            len(report["success_after_failure"])))
    if report["unique_failed_users"] >= threshold:
        reasons.append("{0} different usernames tried".format(report["unique_failed_users"]))
    return ("suspicious" if reasons else "quiet"), reasons


def render(report: dict, state: str, reasons) -> str:
    lines = [
        "logsum  {0}  [{1}]".format(
            "{0} lines, {1} parsed, {2} unparsed".format(
                report["lines"], report["parsed"], report["unparsed"]),
            state.upper()),
        "",
        "failed logins     {0} from {1} address(es), {2} username(s)".format(
            report["failed"], report["unique_failed_ips"], report["unique_failed_users"]),
        "successful logins {0}".format(report["accepted"]),
    ]
    if report["top_ips"]:
        lines.append("")
        lines.append("TOP SOURCE ADDRESSES")
        for address, count in report["top_ips"]:
            lines.append("  {0:>6}  {1}".format(count, address))
    if report["top_users"]:
        lines.append("")
        lines.append("TOP TARGETED USERNAMES")
        for user, count in report["top_users"]:
            lines.append("  {0:>6}  {1}".format(count, user))
    if report["invalid_users"]:
        lines.append("")
        lines.append("USERNAMES THAT DO NOT EXIST HERE")
        for user, count in report["invalid_users"]:
            lines.append("  {0:>6}  {1}".format(count, user))
    if report["success_after_failure"]:
        lines.append("")
        lines.append("FAILED, THEN SUCCEEDED - LOOK AT THESE")
        for item in report["success_after_failure"]:
            lines.append("  {0} logged in as {1} after {2} failure(s)".format(
                item["address"], item["user"], item["failed_before"]))
    if reasons:
        lines.append("")
        lines.append("WHY THIS IS FLAGGED")
        for reason in reasons:
            lines.append("  - " + reason)
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="logsum",
        description="Summarise an sshd auth.log: failed logins, source addresses, "
                    "targeted usernames, and logins that followed failures.",
    )
    parser.add_argument("logfile", nargs="?", help="auth.log to read (default: stdin)")
    parser.add_argument("--top", type=int, default=5, metavar="N",
                        help="rows per table (default: 5)")
    parser.add_argument("--threshold", type=int, default=DEFAULT_THRESHOLD, metavar="N",
                        help="failed logins before the log is called suspicious (default: 10)")
    parser.add_argument("--json", action="store_true", help="print JSON")
    parser.add_argument("--version", action="version", version="%(prog)s " + __version__)
    args = parser.parse_args(argv)

    if args.top < 1:
        print("logsum: --top must be at least 1", file=sys.stderr)
        return 2
    if args.threshold < 1:
        print("logsum: --threshold must be at least 1", file=sys.stderr)
        return 2

    if args.logfile:
        try:
            handle = open(args.logfile, "r", encoding="utf-8", errors="replace")
        except OSError as exc:
            print("logsum: {0}".format(exc), file=sys.stderr)
            return 2
        with handle:
            report = scan(handle, args.top)
    else:
        report = scan(sys.stdin, args.top)

    if report["parsed"] == 0:
        print("logsum: no sshd lines found in the input", file=sys.stderr)
        return 2

    state, reasons = verdict(report, args.threshold)
    if args.json:
        print(json.dumps(dict(report, state=state, reasons=reasons), indent=2))
    else:
        print(render(report, state, reasons))
    return 1 if state == "suspicious" else 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
