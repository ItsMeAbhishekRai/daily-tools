"""agecalc - exact age, next birthday, and the weekday you were born."""
from __future__ import annotations

import argparse
import calendar
import sys
from datetime import date


def parse_date(text: str) -> date:
    """Parse an ISO date, with a message a human can act on."""
    try:
        return date.fromisoformat(text.strip())
    except ValueError:
        raise ValueError("invalid date {0!r} - use YYYY-MM-DD".format(text))


def days_in_month(year: int, month: int) -> int:
    return calendar.monthrange(year, month)[1]


def add_years(day: date, years: int) -> date:
    """The same day ``years`` later, moving 29 February to 1 March when needed."""
    try:
        return day.replace(year=day.year + years)
    except ValueError:
        return date(day.year + years, 3, 1)


def add_months(day: date, months: int) -> date:
    """Month arithmetic that clamps to the end of a short month."""
    month = day.month - 1 + months
    year = day.year + month // 12
    month = month % 12 + 1
    return date(year, month, min(day.day, days_in_month(year, month)))


def next_birthday(dob: date, on: date) -> date:
    """The next time the birthday comes round, today included."""
    candidate = add_years(dob, on.year - dob.year)
    if candidate < on:
        candidate = add_years(dob, on.year - dob.year + 1)
    return candidate


def age(dob: date, on: date) -> dict:
    """Years, months and days between two dates, the way a person counts them."""
    if on < dob:
        raise ValueError("the second date is before the date of birth")

    years = on.year - dob.year
    anniversary = add_years(dob, years)
    if anniversary > on:
        years -= 1
        anniversary = add_years(dob, years)

    months = 0
    cursor = anniversary
    while True:
        step = add_months(cursor, 1)
        if step > on:
            break
        cursor = step
        months += 1

    birthday = next_birthday(dob, on)
    return {
        "years": years,
        "months": months,
        "days": (on - cursor).days,
        "total_days": (on - dob).days,
        "weekday": dob.strftime("%A"),
        "next_birthday": birthday.isoformat(),
        "days_to_next": (birthday - on).days,
    }


def render(dob: date, on: date, result: dict) -> str:
    lines = [
        "born      {0} ({1})".format(dob.isoformat(), result["weekday"]),
        "on        {0}".format(on.isoformat()),
        "",
        "age       {0} years, {1} months, {2} days".format(
            result["years"], result["months"], result["days"]
        ),
        "lived     {0} days".format(result["total_days"]),
        "",
        "next birthday  {0}  (in {1} days)".format(
            result["next_birthday"], result["days_to_next"]
        ),
    ]
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="agecalc",
        description="Exact age in years, months and days, plus the next birthday countdown.",
    )
    parser.add_argument("--dob", required=True, help="date of birth, YYYY-MM-DD")
    parser.add_argument("--on", default=date.today().isoformat(), help="date to measure to (default: today)")
    parser.add_argument("--json", action="store_true", help="print JSON")
    parser.add_argument("--version", action="version", version="agecalc 0.1.0")
    args = parser.parse_args(argv)

    try:
        dob = parse_date(args.dob)
        on = parse_date(args.on)
        result = age(dob, on)
    except ValueError as exc:
        print("agecalc: {0}".format(exc), file=sys.stderr)
        return 2

    if args.json:
        import json

        print(json.dumps(dict(result, dob=dob.isoformat(), on=on.isoformat()), indent=2))
    else:
        print(render(dob, on, result))
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
