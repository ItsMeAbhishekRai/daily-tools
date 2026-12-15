"""Compatibility shim.

The real module is ``gstcalc_main``, which is what gets installed and what gives
this tool a unique import name (DT-20261215-054). ``python src/main.py`` and
``python -m main`` keep working exactly as before.
"""
from __future__ import annotations

import argparse
import math
import sys

from gstcalc_main import *  # noqa: F401,F403
from gstcalc_main import main  # noqa: F401


def money(value) -> Decimal:
    """Round to paise, half-up, the way an invoice does."""
    return Decimal(str(value)).quantize(PAISE, rounding=ROUND_HALF_UP)


def rate_fraction(rate) -> Decimal:
    return Decimal(str(rate)) / Decimal("100")


def add_gst(amount, rate: float):
    """Base amount plus GST. Returns (base, tax, total)."""
    base = money(amount)
    tax = money(base * rate_fraction(rate))
    return base, tax, money(base + tax)


def remove_gst(gross, rate: float):
    """The base amount inside a gross figure. Returns (base, tax, gross)."""
    total = money(gross)
    base = money(total / (Decimal("1") + rate_fraction(rate)))
    return base, money(total - base), total


def split_tax(tax) -> tuple:
    """CGST and SGST, with any leftover paisa going to SGST."""
    total = money(tax)
    cgst = (total / 2).quantize(PAISE, rounding=ROUND_DOWN)
    return cgst, money(total - cgst)


def render(mode: str, rate: float, base, tax, total, split: bool) -> str:
    lines = [
        "mode     {0} GST at {1}%".format(mode, rate),
        "",
        "base     {0:>12}".format(base),
        "gst      {0:>12}".format(tax),
        "total    {0:>12}".format(total),
    ]
    if split:
        cgst, sgst = split_tax(tax)
        lines.append("")
        lines.append("cgst     {0:>12}".format(cgst))
        lines.append("sgst     {0:>12}".format(sgst))
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="gstcalc",
        description="Add GST to an amount, or take it out of a gross amount.",
    )
    parser.add_argument("amount", type=float, help="the amount to work on")
    parser.add_argument("-r", "--rate", type=float, default=18.0, help="GST rate in percent (default: 18)")
    parser.add_argument(
        "-m", "--mode", choices=["add", "remove"], default="add",
        help="add GST to the amount, or remove it from a gross amount",
    )
    parser.add_argument("--split", action="store_true", help="also show CGST and SGST")
    parser.add_argument("--quiet", action="store_true", help="print only the final number")
    parser.add_argument("--json", action="store_true", help="print JSON")
    parser.add_argument("--version", action="version", version="gstcalc 0.1.0")
    args = parser.parse_args(argv)

    # DT-20261215-029 / -030: NaN printed a NaN bill with exit 0, infinity
    # raised decimal.InvalidOperation. Both are rejected up front.
    if not math.isfinite(args.amount):
        print("gstcalc: amount must be a finite number", file=sys.stderr)
        return 2
    if not math.isfinite(args.rate):
        print("gstcalc: rate must be a finite number", file=sys.stderr)
        return 2
    if args.amount < 0:
        print("gstcalc: amount cannot be negative", file=sys.stderr)
        return 2
    if args.rate < 0:
        print("gstcalc: rate cannot be negative", file=sys.stderr)
        return 2

    if args.mode == "add":
        base, tax, total = add_gst(args.amount, args.rate)
    else:
        base, tax, total = remove_gst(args.amount, args.rate)

    if args.quiet:
        print(total)
        return 0
    if args.json:
        import json

        data = {"mode": args.mode, "rate": args.rate, "base": str(base), "tax": str(tax), "total": str(total)}
        if args.split:
            cgst, sgst = split_tax(tax)
            data.update({"cgst": str(cgst), "sgst": str(sgst)})
        print(json.dumps(data, indent=2))
        return 0

    print(render(args.mode, args.rate, base, tax, total, args.split))
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
