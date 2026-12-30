"""logtriage - cluster log lines into templates and point at the unusual ones.

Reads a log file (or stdin), replaces the parts that change on every line -
timestamps, IP addresses, ids, numbers - so that lines carrying the same message
collapse into one template, then reports what stands out: templates that appear
once, and templates that only start appearing near the end of the file.

The late rule needs a log with a start: below LATE_MIN_LINES lines, the last
stretch is one line and says nothing.

This is statistics, not a model: no network, no API key, no subprocess. The file
you name (or stdin) is the only thing it opens, and it writes nothing.
"""
from __future__ import annotations

import argparse
import json
import re
import sys

VERSION = "0.1.0"

DEFAULT_MAX_LINES = 200_000
DEFAULT_TOP = 10
DEFAULT_RARE_MAX = 1
DEFAULT_LATE_WINDOW = 10.0

# The late rule compares the end of a log with its start, so it needs a log with
# a start: below this many lines, the last 10% is one line and means nothing.
LATE_MIN_LINES = 20

# A log line longer than this is cut before it is masked, so one absurd line
# cannot make the regex passes or the stored sample expensive.
MAX_LINE_CHARS = 4096
SAMPLE_CHARS = 400
DISPLAY_CHARS = 96

# Every quantifier is bounded: an adversarial line full of "a@" or digits costs a
# bounded amount of work instead of backtracking over the whole line.
MASKS = [
    # 2026-12-30T09:33:07+05:30, 2026-12-30 09:33:07,123
    ("<TS>", re.compile(
        r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:[.,]\d{1,9})?"
        r"(?:Z|[+-]\d{2}:?\d{2})?")),
    # [30/Dec/2026:09:33:07 +0530] - the common/combined access-log stamp
    ("<TS>", re.compile(
        r"\[\d{1,2}/[A-Za-z]{3}/\d{4}:\d{2}:\d{2}:\d{2}(?: [+-]\d{4})?\]")),
    # Dec 30 09:33:07 - syslog
    ("<TS>", re.compile(r"\b[A-Z][a-z]{2} +\d{1,2} \d{2}:\d{2}:\d{2}\b")),
    # a bare clock time
    ("<TS>", re.compile(r"\b\d{2}:\d{2}:\d{2}(?:[.,]\d{1,9})?\b")),
    ("<UUID>", re.compile(
        r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")),
    ("<EMAIL>", re.compile(
        r"\b[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9-]{1,63}(?:\.[A-Za-z0-9-]{1,63}){1,8}\b")),
    ("<IP>", re.compile(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b")),
    ("<HEX>", re.compile(r"\b0[xX][0-9a-fA-F]{1,64}\b")),
    ("<HEX>", re.compile(r"\b(?=[0-9a-fA-F]*[a-fA-F])[0-9a-fA-F]{8,128}\b")),
    ("<NUM>", re.compile(r"\b\d{1,30}(?:[.,]\d{1,30})*\b")),
]

WHITESPACE = re.compile(r"\s+")


def template(line: str) -> str:
    """The line with everything that varies masked out.

    Two lines with the same template are the same message with different
    arguments. The masks run in a fixed order - timestamps and ids before plain
    numbers - so a date's digits are never eaten by the number mask.
    """
    out = line
    for replacement, pattern in MASKS:
        if replacement == "<EMAIL>" and "@" not in out:
            continue
        out = pattern.sub(replacement, out)
    return WHITESPACE.sub(" ", out).strip()


def shorten(text: str, width: int = DISPLAY_CHARS) -> str:
    """One line, cut to fit a terminal row."""
    text = text.replace("\t", " ").rstrip()
    if len(text) <= width:
        return text
    return text[: width - 3] + "..."


def scan(lines, max_lines=DEFAULT_MAX_LINES, samples=2, rare_max=DEFAULT_RARE_MAX,
         late_window=DEFAULT_LATE_WINDOW, top=DEFAULT_TOP) -> dict:
    """Cluster the lines and pick out the unusual templates.

    ``lines`` is any iterable of strings, so a large log is streamed, not loaded.
    Nothing is raised for a line that does not look like a log line: it simply
    becomes its own template.
    """
    clusters = {}
    total = 0
    blank = 0
    truncated = False

    for raw in lines:
        if total >= max_lines:
            truncated = True
            break
        line = raw.rstrip("\r\n")
        if len(line) > MAX_LINE_CHARS:
            line = line[:MAX_LINE_CHARS] + " ..."
        if not line.strip():
            blank += 1
            continue
        total += 1
        key = template(line)
        entry = clusters.get(key)
        if entry is None:
            clusters[key] = {
                "template": key,
                "count": 1,
                "first": total,
                "last": total,
                "samples": [{"line": total, "text": shorten(line.strip(), SAMPLE_CHARS)}],
            }
        else:
            entry["count"] += 1
            entry["last"] = total
            if len(entry["samples"]) < samples:
                entry["samples"].append(
                    {"line": total, "text": shorten(line.strip(), SAMPLE_CHARS)})

    late_start = total * (1.0 - late_window / 100.0) if total else 0.0
    late_applies = total >= LATE_MIN_LINES and late_window > 0
    unusual = []
    for entry in clusters.values():
        reasons = []
        if entry["count"] <= rare_max:
            reasons.append("rare")
        elif (late_applies and entry["first"] > late_start
                and entry["count"] <= 0.2 * total):
            # New, and still small: a template that arrives late and then takes
            # over the log is the new normal, not an anomaly.
            reasons.append("late")
        if reasons:
            entry["reasons"] = reasons
            entry["first_percent"] = round(100.0 * entry["first"] / total, 1) if total else 0.0
            unusual.append(entry)

    unusual.sort(key=lambda item: (item["count"], item["first"]))
    ranked = sorted(clusters.values(), key=lambda item: (-item["count"], item["first"]))
    for entry in ranked:
        entry["percent"] = round(100.0 * entry["count"] / total, 1) if total else 0.0

    return {
        "lines": total,
        "blank_lines": blank,
        "templates": len(clusters),
        "max_lines": max_lines,
        "truncated": truncated,
        "rare_max": rare_max,
        "late_window": late_window,
        "late_min_lines": LATE_MIN_LINES,
        "top": ranked[:top],
        "unusual": unusual,
        "unusual_count": len(unusual),
    }


def describe(item: dict) -> str:
    """One header line for an unusual template."""
    parts = []
    if "rare" in item["reasons"]:
        parts.append("rare: seen {0} time{1}, line {2}".format(
            item["count"], "" if item["count"] == 1 else "s", item["first"]))
    if "late" in item["reasons"]:
        parts.append("late: first seen at line {0} ({1}% of the way in), {2} times".format(
            item["first"], item["first_percent"], item["count"]))
    return "; ".join(parts)


def render(report: dict) -> str:
    """The text report, in the order a person reads it."""
    out = [
        "logtriage: {0} lines, {1} templates, {2} unusual".format(
            report["lines"], report["templates"], report["unusual_count"])
    ]
    if report["truncated"]:
        out.append("  stopped at --max-lines {0}; the rest of the file was not read".format(
            report["max_lines"]))
    out.append("")
    out.append("TOP TEMPLATES")
    out.append("  {0:>7}  {1:>6}  {2:>6}  {3}".format("count", "share", "first", "template"))
    for row in report["top"]:
        out.append("  {0:>7}  {1:>5}%  {2:>6}  {3}".format(
            row["count"], row["percent"], row["first"], shorten(row["template"])))
    out.append("")
    if not report["unusual"]:
        out.append("UNUSUAL TEMPLATES (0)")
        out.append("  nothing stands out: every template repeats")
    else:
        out.append("UNUSUAL TEMPLATES ({0})".format(len(report["unusual"])))
        for item in report["unusual"]:
            out.append("")
            out.append("  " + describe(item))
            for sample in item["samples"]:
                out.append("    line {0}: {1}".format(sample["line"], shorten(sample["text"])))
    return "\n".join(out)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="logtriage",
        description="Cluster log lines into templates and point at the unusual ones.",
    )
    parser.add_argument("logfile", nargs="?",
                        help="log file to read (default: stdin)")
    parser.add_argument("--top", type=int, default=DEFAULT_TOP, metavar="N",
                        help="templates to show in the ranking (default: {0})".format(DEFAULT_TOP))
    parser.add_argument("--rare-max", type=int, default=DEFAULT_RARE_MAX, metavar="N",
                        help="a template seen at most N times is unusual (default: {0})".format(
                            DEFAULT_RARE_MAX))
    parser.add_argument("--late-window", type=float, default=DEFAULT_LATE_WINDOW, metavar="PCT",
                        help="a template first seen in the last PCT%% of the log is unusual "
                             "(default: {0}; 0 turns it off; needs {1}+ lines)".format(
                                 DEFAULT_LATE_WINDOW, LATE_MIN_LINES))
    parser.add_argument("--max-lines", type=int, default=DEFAULT_MAX_LINES, metavar="N",
                        help="stop after N non-blank lines (default: {0})".format(DEFAULT_MAX_LINES))
    parser.add_argument("--json", action="store_true", help="print JSON instead of text")
    parser.add_argument("--version", action="version", version="logtriage " + VERSION)
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.top < 1:
        parser.error("--top must be 1 or more")
    if args.rare_max < 0:
        parser.error("--rare-max cannot be negative")
    if not 0.0 <= args.late_window <= 100.0:
        parser.error("--late-window must be between 0 and 100")
    if args.max_lines < 1:
        parser.error("--max-lines must be 1 or more")

    handle = None
    try:
        if args.logfile:
            handle = open(args.logfile, "r", encoding="utf-8", errors="replace")
            report = scan(handle, args.max_lines, 2, args.rare_max, args.late_window, args.top)
        else:
            report = scan(sys.stdin, args.max_lines, 2, args.rare_max, args.late_window, args.top)
    except OSError as exc:
        print("logtriage: {0}".format(exc), file=sys.stderr)
        return 2
    finally:
        if handle is not None:
            handle.close()

    if report["lines"] == 0:
        print("logtriage: no log lines found", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(render(report))
    return 1 if report["unusual_count"] else 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
