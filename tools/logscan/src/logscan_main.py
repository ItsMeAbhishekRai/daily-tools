"""logscan - what is actually in this access log?

Understands the common log format and the combined log format, which is what
nginx and Apache write by default.
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import Counter

LINE = re.compile(
    r'^(?P<ip>\S+) \S+ \S+ \[(?P<time>[^\]]+)\] "(?P<method>\S+) (?P<path>\S+)[^"]*" '
    r"(?P<status>\d{3}) (?P<size>\S+)"
)


def scan(text, top: int = 10) -> dict:
    """Count the interesting things in a log. Unparsed lines are counted, not raised.

    DT-20261215-043: ``text`` may be an iterable of lines, so a multi-gigabyte
    access log is never held in memory.
    """
    total = 0
    matched = 0
    ips = Counter()
    statuses = Counter()
    paths = Counter()
    methods = Counter()
    errors = 0
    bytes_sent = 0

    lines = text.splitlines() if isinstance(text, str) else text
    for line in lines:
        line = line.strip()
        if not line:
            continue
        total += 1
        found = LINE.match(line)
        if not found:
            continue
        matched += 1
        ips[found.group("ip")] += 1
        status = found.group("status")
        statuses[status] += 1
        if status.startswith(("4", "5")):
            errors += 1
        paths[found.group("path")] += 1
        methods[found.group("method")] += 1
        size = found.group("size")
        if size.isdigit():
            bytes_sent += int(size)

    return {
        "lines": total,
        "parsed": matched,
        "unparsed": total - matched,
        "errors": errors,
        "error_percent": round(100.0 * errors / matched, 1) if matched else 0.0,
        "bytes": bytes_sent,
        "top_ips": ips.most_common(top),
        "statuses": dict(sorted(statuses.items())),
        "top_paths": paths.most_common(top),
        "methods": dict(methods),
    }


def render(report: dict) -> str:
    lines = [
        "{0} lines, {1} parsed, {2} unparsed".format(
            report["lines"], report["parsed"], report["unparsed"]
        ),
        "errors (4xx/5xx): {0} ({1}%)".format(report["errors"], report["error_percent"]),
        "bytes sent: {0}".format(report["bytes"]),
        "",
        "methods  " + "  ".join(
            "{0}={1}".format(name, count) for name, count in sorted(report["methods"].items())
        ),
        "statuses " + "  ".join(
            "{0}={1}".format(code, count) for code, count in report["statuses"].items()
        ),
    ]
    if report["top_ips"]:
        lines.append("")
        lines.append("TOP IPS")
        for ip, count in report["top_ips"]:
            lines.append("  {0:>7}  {1}".format(count, ip))
    if report["top_paths"]:
        lines.append("")
        lines.append("TOP PATHS")
        for path, count in report["top_paths"]:
            lines.append("  {0:>7}  {1}".format(count, path))
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="logscan",
        description="Summarise an nginx or Apache access log: top IPs, status codes and paths.",
    )
    parser.add_argument("logfile", nargs="?", help="log file to read (default: stdin)")
    parser.add_argument("--top", type=int, default=10, metavar="N", help="rows per table (default: 10)")
    parser.add_argument("--json", action="store_true", help="print JSON instead of text")
    parser.add_argument("--version", action="version", version="logscan 0.1.0")
    args = parser.parse_args(argv)

    if args.logfile:
        try:
            handle = open(args.logfile, "r", encoding="utf-8", errors="replace")
        except OSError as exc:
            print("logscan: {0}".format(exc), file=sys.stderr)
            return 2
        with handle:
            report = scan(handle, args.top)
    else:
        report = scan(sys.stdin, args.top)
    if report["parsed"] == 0:
        print("logscan: no access-log lines found", file=sys.stderr)
        return 2

    if args.json:
        import json

        print(json.dumps(report, indent=2))
    else:
        print(render(report))
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
