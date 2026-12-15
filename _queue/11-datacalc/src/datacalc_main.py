"""datacalc - how far does your daily data allowance actually go?"""
from __future__ import annotations

import argparse
import math
import sys

# megabytes per hour, from published operator figures
ACTIVITIES = {
    "sd": ("SD video", 700.0),
    "hd": ("HD video", 1500.0),
    "video4k": ("4K video", 7000.0),
    "call": ("Video call", 180.0),
    "music": ("Music streaming", 60.0),
    "browse": ("Web browsing", 200.0),
    "game": ("Online gaming", 300.0),
}


def daily_allowance(plan_gb: float, days: int) -> float:
    """Megabytes per day from a monthly plan."""
    if days <= 0:
        raise ValueError("days must be at least 1")
    if not math.isfinite(plan_gb):
        raise ValueError("plan size must be a finite number")
    if plan_gb < 0:
        raise ValueError("plan size cannot be negative")
    return plan_gb * 1000.0 / days


def hours_for(allowance_mb: float, mb_per_hour: float) -> float:
    if mb_per_hour <= 0:
        raise ValueError("megabytes per hour must be positive")
    return allowance_mb / mb_per_hour


def table(allowance_mb: float, mb_per_hour: float = None) -> dict:
    """Hours available per activity, or for one custom rate."""
    if mb_per_hour is not None:
        return {"custom": hours_for(allowance_mb, mb_per_hour)}
    return {key: hours_for(allowance_mb, rate) for key, (_label, rate) in ACTIVITIES.items()}


def render(plan_gb: float, days: int, allowance_mb: float, rows: dict) -> str:
    lines = [
        "plan      {0:g} GB over {1} days".format(plan_gb, days),
        "per day   {0:,.0f} MB".format(allowance_mb),
        "",
        "WHAT THAT BUYS PER DAY",
    ]
    for key, value in rows.items():
        label = ACTIVITIES[key][0] if key in ACTIVITIES else "Custom rate"
        lines.append("  {0:<16}{1:>6.1f} hours".format(label, value))
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="datacalc",
        description="Turn a monthly data plan into a daily allowance, and into hours of real activities.",
    )
    parser.add_argument("-p", "--plan", type=float, required=True, help="plan size in GB")
    parser.add_argument("-d", "--days", type=int, default=30, help="days in the billing cycle (default: 30)")
    parser.add_argument("-a", "--activity", choices=sorted(ACTIVITIES), help="show hours for one activity only")
    parser.add_argument("--mb-per-hour", type=float, help="use your own figure instead of the built-in ones")
    parser.add_argument("--list", action="store_true", help="show the built-in data rates")
    parser.add_argument("--json", action="store_true", help="print JSON")
    parser.add_argument("--version", action="version", version="datacalc 0.1.0")
    args = parser.parse_args(argv)

    if args.list:
        for key, (label, rate) in sorted(ACTIVITIES.items()):
            print("{0:<10}{1:<16}{2:>7.0f} MB/hour".format(key, label, rate))
        return 0

    try:
        allowance = daily_allowance(args.plan, args.days)
        if args.mb_per_hour is not None:
            rows = table(allowance, args.mb_per_hour)
        elif args.activity:
            rows = {args.activity: hours_for(allowance, ACTIVITIES[args.activity][1])}
        else:
            rows = table(allowance)
    except ValueError as exc:
        print("datacalc: {0}".format(exc), file=sys.stderr)
        return 2

    if args.json:
        import json

        print(json.dumps({"plan_gb": args.plan, "days": args.days,
                          "daily_mb": round(allowance, 1),
                          "hours": {k: round(v, 2) for k, v in rows.items()}}, indent=2))
    else:
        print(render(args.plan, args.days, allowance, rows))
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
