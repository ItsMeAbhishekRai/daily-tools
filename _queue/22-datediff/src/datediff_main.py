"""datediff - count days and working days between two dates.

Everything is local: the two dates you type and an optional holiday file are the
only inputs. Nothing is fetched, nothing is written, and the day loop is bounded
so a silly date range cannot hang the terminal.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date, timedelta

WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
DEFAULT_WEEKEND = "sat,sun"

# Bounds so a typo like 0001-01-01 -> 9999-12-31 is refused, not walked.
MAX_SPAN_DAYS = 73_050  # 200 years
MAX_HOLIDAY_BYTES = 1024 * 1024  # 1 MiB holiday file
MAX_HOLIDAYS = 10_000
MAX_LISTED = 12  # holidays shown in the text report before "and N more"

ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class InputError(Exception):
    """Bad input: a date, a weekday name, or a holiday file we cannot use."""


def parse_date(text: str, what: str = "date") -> date:
    """Parse a strict YYYY-MM-DD date or raise InputError."""
    value = str(text).strip()
    if not ISO_DATE.match(value):
        raise InputError("not a YYYY-MM-DD {0}: {1!r}".format(what, text))
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise InputError("not a real calendar {0}: {1!r}".format(what, value))


def parse_weekend(text: str) -> frozenset:
    """Turn 'sat,sun' (or 'none') into the set of weekday numbers that are off."""
    raw = str(text).strip().lower()
    if raw == "none":
        return frozenset()
    tokens = [token.strip() for token in raw.replace(",", " ").split()]
    if not tokens:
        raise InputError("--weekend needs day names like sat,sun, or 'none'")
    days = set()
    for token in tokens:
        if token == "none":
            raise InputError("--weekend 'none' cannot be combined with day names")
        if token not in WEEKDAYS:
            raise InputError(
                "unknown weekday {0!r} in --weekend; use {1} or 'none'".format(
                    token, ", ".join(WEEKDAYS)))
        days.add(WEEKDAYS.index(token))
    return frozenset(days)


def read_holidays(path) -> set:
    """Read YYYY-MM-DD dates from a text file, ignoring blanks and # comments."""
    try:
        with open(str(path), "rb") as handle:
            raw = handle.read(MAX_HOLIDAY_BYTES + 1)
    except OSError as exc:
        raise InputError("cannot read holidays file {0}: {1}".format(path, exc.strerror or exc))
    if len(raw) > MAX_HOLIDAY_BYTES:
        raise InputError(
            "holidays file {0} is larger than {1} bytes".format(path, MAX_HOLIDAY_BYTES))
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise InputError("holidays file {0} is not valid UTF-8 text".format(path))

    holidays = set()
    entries = 0
    for number, line in enumerate(text.splitlines(), 1):
        content = line.split("#", 1)[0].strip()
        if not content:
            continue
        entries += 1
        if entries > MAX_HOLIDAYS:
            raise InputError(
                "holidays file {0} has more than {1} entries".format(path, MAX_HOLIDAYS))
        try:
            holidays.add(parse_date(content, "holiday"))
        except InputError:
            # Never echo more of the line than needed: the file is not ours.
            snippet = content[:32] + ("..." if len(content) > 32 else "")
            raise InputError(
                "{0} line {1}: bad holiday date {2!r} (expected YYYY-MM-DD)".format(
                    path, number, snippet))
    return holidays


def compute(start: date, end: date, inclusive: bool, weekend, holidays) -> dict:
    """Count calendar, weekend, holiday and working days across the span."""
    if end < start:
        raise InputError(
            "end date {0} is before start date {1}".format(end.isoformat(), start.isoformat()))
    last = end if inclusive else end - timedelta(days=1)
    total = (last - start).days + 1 if last >= start else 0
    if total > MAX_SPAN_DAYS:
        raise InputError(
            "span is {0} days; the limit is {1} days (200 years)".format(total, MAX_SPAN_DAYS))

    weekend_days = 0
    holiday_hits = []
    for offset in range(total):
        day = start + timedelta(days=offset)
        if day.weekday() in weekend:
            weekend_days += 1
        elif day in holidays:
            holiday_hits.append(day.isoformat())

    return {
        "start": start.isoformat(),
        "end": end.isoformat(),
        "inclusive": bool(inclusive),
        "calendar_days": total,
        "weeks": round(total / 7, 2),
        "weekdays": total - weekend_days,
        "weekend_days": weekend_days,
        "holidays": len(holiday_hits),
        "holiday_dates": holiday_hits,
        "working_days": total - weekend_days - len(holiday_hits),
    }


def format_report(report: dict, weekend_label: str) -> str:
    """Render the human-readable report."""
    lines = [
        "{0} -> {1} ({2})".format(
            report["start"],
            report["end"],
            "both dates counted" if report["inclusive"] else "end date not counted",
        ),
        "  {0:<16}{1}".format("calendar days", report["calendar_days"]),
        "  {0:<16}{1}".format("weeks", report["weeks"]),
        "  {0:<16}{1}".format("weekdays", report["weekdays"]),
        "  {0:<16}{1}".format("weekend days", report["weekend_days"]),
    ]
    holidays = report["holiday_dates"]
    if holidays:
        shown = ", ".join(holidays[:MAX_LISTED])
        if len(holidays) > MAX_LISTED:
            shown += " and {0} more".format(len(holidays) - MAX_LISTED)
        lines.append("  {0:<16}{1}  ({2})".format("holidays", len(holidays), shown))
    else:
        lines.append("  {0:<16}{1}".format("holidays", 0))
    lines.append("  {0:<16}{1}".format("working days", report["working_days"]))
    lines.append("  (days off: {0})".format(weekend_label))
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="datediff",
        description="Count days and working days between two dates, skipping weekends and holidays.",
    )
    parser.add_argument("start", help="start date, YYYY-MM-DD")
    parser.add_argument("end", help="end date, YYYY-MM-DD")
    parser.add_argument(
        "--inclusive", action="store_true",
        help="count both the start and the end date (default: end date not counted)")
    parser.add_argument(
        "--weekend", default=DEFAULT_WEEKEND, metavar="DAYS",
        help="comma-separated days off from mon..sun, or 'none' (default: sat,sun)")
    parser.add_argument(
        "--holidays", metavar="FILE",
        help="file of YYYY-MM-DD holidays, one per line; # starts a comment")
    parser.add_argument(
        "--json", action="store_true", help="machine-readable JSON output")
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        start = parse_date(args.start, "start date")
        end = parse_date(args.end, "end date")
        weekend = parse_weekend(args.weekend)
        holidays = read_holidays(args.holidays) if args.holidays else set()
        report = compute(start, end, args.inclusive, weekend, holidays)
    except InputError as exc:
        print("datediff: {0}".format(exc), file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(report, indent=2))
        return 0

    weekend_label = "none" if not weekend else ", ".join(
        WEEKDAYS[day] for day in sorted(weekend))
    print(format_report(report, weekend_label))
    return 0


if __name__ == "__main__":
    sys.exit(main())
