"""cronlint - check a crontab before you install it.

Every field is validated, every line is explained in plain English, and the next
few run times are computed - so a job that would never fire, or that fires at
02:30 when you meant 02:00, is caught before it reaches a server.

The tool never runs the commands it reads, and it never touches the real
crontab. It parses text you hand it.
"""
from __future__ import annotations

import argparse
import json
import os
import stat
import sys
from dataclasses import dataclass
from datetime import datetime, timedelta

VERSION = "0.1.0"
MAX_BYTES = 1 << 20      # a crontab bigger than 1 MiB is not a crontab
HORIZON_DAYS = 366 * 5   # how far ahead to look before saying "never"
MAX_NEXT = 20            # cap on --next, so the output stays bounded

MONTHS = {name: index for index, name in enumerate(
    ("JAN", "FEB", "MAR", "APR", "MAY", "JUN",
     "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"), 1)}
MONTH_LABELS = ("January", "February", "March", "April", "May", "June", "July",
                "August", "September", "October", "November", "December")
DAYS = {name: index for index, name in enumerate(
    ("SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"))}
DAY_LABELS = ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat")
MONTH_BY_NUMBER = {number: name for number, name in enumerate(MONTH_LABELS, 1)}

# name, low, high, accepted names
FIELDS = (
    ("minute", 0, 59, None),
    ("hour", 0, 23, None),
    ("day of month", 1, 31, None),
    ("month", 1, 12, MONTHS),
    ("day of week", 0, 7, DAYS),
)

MACROS = {
    "@yearly": "0 0 1 1 *",
    "@annually": "0 0 1 1 *",
    "@monthly": "0 0 1 * *",
    "@weekly": "0 0 * * 0",
    "@daily": "0 0 * * *",
    "@midnight": "0 0 * * *",
    "@hourly": "0 * * * *",
}


class CronError(ValueError):
    """A line, or one field of it, that cron would not accept."""


class InputError(Exception):
    """The input could not be read at all."""


@dataclass(frozen=True)
class Schedule:
    """One parsed five-field time specification."""

    minutes: frozenset
    hours: frozenset
    days: frozenset
    months: frozenset
    weekdays: frozenset
    dom_star: bool
    dow_star: bool
    fields: str


def _field_value(token: str, name: str, low: int, high: int, names) -> int:
    """One number or name inside one field, checked against its bounds."""
    text = token.strip()
    if not text:
        raise CronError("{0}: empty value".format(name))
    if names and text.upper() in names:
        return names[text.upper()]
    if not (text.isascii() and text.isdigit()):
        hint = " (or a name: {0})".format("-".join(names)) if names else ""
        raise CronError("{0}: '{1}' is not a number{2}".format(name, text, hint))
    value = int(text)
    if value < low or value > high:
        raise CronError("{0}: {1} is outside {2}-{3}".format(name, value, low, high))
    return value


def parse_field(text: str, name: str, low: int, high: int, names=None):
    """One field into (values, is_star).

    Understands *, lists, ranges, steps, names, and every combination of them -
    ``*/15``, ``9-17``, ``0,30``, ``MON-FRI``, ``5/10``, ``JAN-MAR/2``.
    """
    values = set()
    star = text.split("/")[0] == "*"
    for chunk in text.split(","):
        chunk = chunk.strip()
        if not chunk:
            raise CronError("{0}: empty entry in '{1}'".format(name, text))
        step = 1
        base = chunk
        if "/" in chunk:
            base, _, step_text = chunk.partition("/")
            if not (step_text.isascii() and step_text.isdigit()) or int(step_text) < 1:
                raise CronError(
                    "{0}: step '{1}' must be a whole number of at least 1".format(name, step_text))
            step = int(step_text)
        if base.strip() == "*":
            start, end = low, high
        elif "-" in base:
            left, _, right = base.partition("-")
            start = _field_value(left, name, low, high, names)
            end = _field_value(right, name, low, high, names)
            if start > end:
                raise CronError(
                    "{0}: range '{1}' runs backwards - put the smaller number first".format(name, base))
        else:
            start = _field_value(base, name, low, high, names)
            end = high if step > 1 else start
        values.update(range(start, end + 1, step))
    return frozenset(values), star


def parse_schedule(text: str) -> Schedule:
    """Five whitespace-separated fields into a Schedule."""
    parts = text.split()
    if len(parts) != 5:
        raise CronError("expected 5 time fields, found {0}".format(len(parts)))
    parsed = [parse_field(part, *spec) for part, spec in zip(parts, FIELDS)]
    minutes, hours, days, months, weekdays = parsed
    return Schedule(
        minutes=minutes[0],
        hours=hours[0],
        days=days[0],
        months=months[0],
        # cron accepts both 0 and 7 for Sunday; 7 wraps onto 0.
        weekdays=frozenset(value % 7 for value in weekdays[0]),
        dom_star=days[1],
        dow_star=weekdays[1],
        fields=" ".join(parts),
    )


def day_matches(schedule: Schedule, day: datetime) -> bool:
    """Does the date part of a schedule match this day?

    When both day-of-month and day-of-week are restricted, cron ORs them - the
    single most misunderstood rule in crontab syntax.
    """
    if day.month not in schedule.months:
        return False
    dom = day.day in schedule.days
    dow = (day.isoweekday() % 7) in schedule.weekdays
    if schedule.dom_star and schedule.dow_star:
        return True
    if schedule.dom_star:
        return dow
    if schedule.dow_star:
        return dom
    return dom or dow


def matches(schedule: Schedule, moment: datetime) -> bool:
    """Does this schedule fire at this minute?"""
    return (moment.minute in schedule.minutes
            and moment.hour in schedule.hours
            and day_matches(schedule, moment))


def next_runs(schedule: Schedule, start: datetime, count: int = 2) -> list:
    """The next ``count`` run times strictly after ``start``.

    Walks days, not minutes, so a sparse schedule costs a few thousand cheap
    comparisons instead of a few million. Gives up after HORIZON_DAYS.
    """
    if count <= 0:
        return []
    hours = sorted(schedule.hours)
    minutes = sorted(schedule.minutes)
    runs = []
    day = start.replace(hour=0, minute=0, second=0, microsecond=0)
    for _ in range(HORIZON_DAYS):
        if day_matches(schedule, day):
            for hour in hours:
                for minute in minutes:
                    moment = day.replace(hour=hour, minute=minute)
                    if moment > start:
                        runs.append(moment)
                        if len(runs) >= count:
                            return runs
        day += timedelta(days=1)
    return runs


def _list(values) -> str:
    return ", ".join(str(value) for value in values)


def _compact(values) -> str:
    """[9, 10, 11, 17] -> "9-11, 17", so long schedules stay readable."""
    values = sorted(values)
    if not values:
        return ""
    runs = []
    start = previous = values[0]
    for value in values[1:]:
        if value == previous + 1:
            previous = value
            continue
        runs.append((start, previous))
        start = previous = value
    runs.append((start, previous))
    return ", ".join(str(low) if low == high else "{0}-{1}".format(low, high)
                     for low, high in runs)


def _compact_labels(values, labels) -> str:
    """"_compact" for a set of numbers that have names, like weekdays."""
    parts = []
    for chunk in _compact(values).split(", "):
        if "-" in chunk:
            low, high = chunk.split("-")
            parts.append("{0}-{1}".format(labels[int(low)], labels[int(high)]))
        else:
            parts.append(labels[int(chunk)])
    return ", ".join(parts)


def day_part(schedule: Schedule) -> str:
    """The date half of the plain-English description."""
    if schedule.dom_star and schedule.dow_star:
        return "every day"
    if schedule.dom_star:
        return "on " + _compact_labels(schedule.weekdays, DAY_LABELS)
    days = _compact(schedule.days)
    if schedule.dow_star:
        return "on day {0} of the month".format(days)
    return "on day {0} of the month, or on {1} - cron uses OR".format(
        days, _compact_labels(schedule.weekdays, DAY_LABELS))


def explain(schedule: Schedule) -> str:
    """One sentence saying when this line runs."""
    hours = sorted(schedule.hours)
    minutes = sorted(schedule.minutes)
    slots = len(hours) * len(minutes)
    if slots == 24 * 60:
        when = "every minute"
    elif slots <= 6:
        when = "at " + ", ".join(
            "{0:02d}:{1:02d}".format(hour, minute) for hour in hours for minute in minutes)
    else:
        hour_part = "every hour" if len(hours) == 24 else "hours " + _compact(hours)
        minute_part = ("minute {0}".format(minutes[0]) if len(minutes) == 1
                       else "minutes " + _compact(minutes))
        when = "at {0} past {1}".format(minute_part, hour_part)
    parts = [when, day_part(schedule)]
    if len(schedule.months) != 12:
        parts.append("in " + _compact_labels(schedule.months, MONTH_BY_NUMBER))
    return ", ".join(parts)


def parse_when(text: str) -> datetime:
    """An ISO 8601 instant, without seconds, in local time."""
    cleaned = text.strip()
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"
    try:
        moment = datetime.fromisoformat(cleaned)
    except ValueError:
        raise ValueError("'{0}' is not an ISO 8601 date and time".format(text))
    if moment.tzinfo is not None:
        moment = moment.astimezone().replace(tzinfo=None)
    return moment.replace(second=0, microsecond=0)


def read_input(path: str) -> str:
    """The crontab text, from a file or stdin, capped at MAX_BYTES."""
    if path in ("-", ""):
        stream = getattr(sys.stdin, "buffer", sys.stdin)
        data = stream.read(MAX_BYTES + 1)
        if isinstance(data, str):
            data = data.encode("utf-8", "replace")
    else:
        try:
            status = os.stat(path)
        except OSError as exc:
            raise InputError("cannot read {0}: {1}".format(path, exc.strerror))
        if not stat.S_ISREG(status.st_mode):
            raise InputError("{0} is not a regular file".format(path))
        if status.st_size > MAX_BYTES:
            raise InputError("{0} is larger than {1} bytes".format(path, MAX_BYTES))
        with open(path, "rb") as handle:
            data = handle.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise InputError("input is larger than {0} bytes".format(MAX_BYTES))
    return data.decode("utf-8", "replace")


def analyse_line(number: int, raw: str, user_column: bool = False,
                 at: datetime = None, next_count: int = 2) -> dict:
    """Everything the report needs about one line of the file."""
    info = {
        "line": number,
        "raw": raw.strip(),
        "kind": "cron",
        "command": "",
        "explanation": "",
        "next": [],
        "warnings": [],
        "error": None,
    }
    text = raw.strip()
    if not text or text.startswith("#"):
        info["kind"] = "comment"
        return info

    if "=" in text and text.split("=")[0].strip().isidentifier():
        info["kind"] = "environment"
        info["command"] = text
        return info

    if text.startswith("@"):
        pieces = text.split(None, 1)
        macro = pieces[0].lower()
        command = pieces[1].strip() if len(pieces) > 1 else ""
        info["kind"] = "macro"
        info["command"] = command
        if not command:
            info["error"] = "no command after {0}".format(macro)
            return info
        if macro == "@reboot":
            info["explanation"] = "once, when the cron daemon starts"
            return info
        if macro not in MACROS:
            info["error"] = "unknown macro '{0}' - known: {1}, @reboot".format(
                macro, ", ".join(sorted(MACROS)))
            return info
        text = MACROS[macro] + " " + command

    limit = 6 if user_column else 5
    parts = text.split(None, limit)
    if len(parts) < limit + 1:
        info["error"] = "expected 5 time fields and a command, found {0} field(s)".format(
            len(parts))
        return info

    if user_column:
        info["user"] = parts[5]
        command = parts[6].strip() if len(parts) > 6 else ""
    else:
        command = parts[5].strip()
    info["command"] = command

    try:
        schedule = parse_schedule(" ".join(parts[:5]))
    except CronError as exc:
        info["error"] = str(exc)
        return info
    info["explanation"] = explain(schedule)

    if not command:
        info["error"] = "no command to run"
        return info
    if not schedule.dom_star and not schedule.dow_star:
        info["warnings"].append(
            "both day-of-month and day-of-week are set - cron uses OR, not AND")
    if "%" in command and "\\%" not in command:
        info["warnings"].append(
            "an un-escaped % in the command becomes a newline in cron - write \\% for a "
            "literal one")
    if any(part.endswith("/1") for part in schedule.fields.split()):
        info["warnings"].append("a step of 1 means the same as *")

    runs = next_runs(schedule, at, max(next_count, 1))
    info["next"] = [run.isoformat(sep=" ", timespec="minutes") for run in runs[:next_count]]
    if not runs:
        info["error"] = "this schedule never runs - no match in the next {0} years".format(
            HORIZON_DAYS // 366)
    return info


def render(info: dict, show_next: bool = True) -> list:
    """The report lines for one entry."""
    lines = ["line {0}  {1}".format(info["line"], info["raw"])]
    if info["error"]:
        lines.append("        error: " + info["error"])
        return lines
    if info.get("user"):
        lines.append("        user: {0}".format(info["user"]))
    lines.append("        " + info["explanation"])
    for warning in info["warnings"]:
        lines.append("        warning: " + warning)
    if show_next and info["next"]:
        lines.append("        next: " + ", ".join(info["next"]))
    return lines


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="cronlint",
        description="Check a crontab before you install it: syntax, plain-English "
                    "meaning, and the next run times.",
    )
    parser.add_argument("file", nargs="?", default="-",
                        help="crontab to read, or - for stdin (default: stdin)")
    parser.add_argument("--at", metavar="WHEN",
                        help="reference time for the next runs, ISO 8601 (default: now)")
    parser.add_argument("--next", type=int, default=2, metavar="N",
                        help="upcoming runs to show per line (default: 2, max {0})".format(MAX_NEXT))
    parser.add_argument("--quiet", action="store_true",
                        help="print only lines that have a warning or an error")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--user-column", action="store_true",
                        help="the 6th field is the user, as in /etc/crontab")
    parser.add_argument("--version", action="version", version="cronlint " + VERSION)
    args = parser.parse_args(argv)

    if args.next < 0 or args.next > MAX_NEXT:
        print("cronlint: --next must be between 0 and {0}".format(MAX_NEXT), file=sys.stderr)
        return 2
    try:
        at = parse_when(args.at) if args.at else datetime.now().replace(second=0, microsecond=0)
    except ValueError as exc:
        print("cronlint: --at: {0}".format(exc), file=sys.stderr)
        return 2
    try:
        text = read_input(args.file)
    except InputError as exc:
        print("cronlint: {0}".format(exc), file=sys.stderr)
        return 2

    entries = []
    seen = {}
    for number, raw in enumerate(text.splitlines(), 1):
        info = analyse_line(number, raw, user_column=args.user_column,
                            at=at, next_count=args.next)
        if info["kind"] == "cron" and not info["error"]:
            key = (info["explanation"], info["command"])
            if key in seen:
                info["warnings"].append(
                    "same schedule and command as line {0}".format(seen[key]))
            else:
                seen[key] = number
        entries.append(info)

    cron_entries = [entry for entry in entries if entry["kind"] in ("cron", "macro")]
    ok = sum(1 for entry in cron_entries if not entry["error"] and not entry["warnings"])
    warnings = sum(1 for entry in cron_entries if entry["warnings"] and not entry["error"])
    errors = sum(1 for entry in cron_entries if entry["error"])

    if args.json:
        print(json.dumps({
            "source": args.file,
            "reference": at.isoformat(sep=" ", timespec="minutes"),
            "lines": entries,
            "summary": {"lines": len(cron_entries), "ok": ok,
                        "warnings": warnings, "errors": errors},
        }, indent=2))
    else:
        print("cronlint: {0} cron line(s) from {1}".format(len(cron_entries), args.file))
        print("reference time {0} ({1})".format(
            at.isoformat(sep=" ", timespec="minutes"), at.strftime("%A")))
        for entry in entries:
            if entry["kind"] not in ("cron", "macro"):
                continue
            if args.quiet and not entry["error"] and not entry["warnings"]:
                continue
            print()
            for line in render(entry, show_next=args.next > 0):
                print(line)
        print()
        print("{0} ok, {1} warning(s), {2} error(s)".format(ok, warnings, errors))

    return 1 if (warnings or errors) else 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
