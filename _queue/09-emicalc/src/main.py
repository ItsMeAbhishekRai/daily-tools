"""Compatibility shim.

The real module is ``emicalc_main``, which is what gets installed and what gives
this tool a unique import name (DT-20261215-054). ``python src/main.py`` and
``python -m main`` keep working exactly as before.
"""
from __future__ import annotations

import argparse
import math
import sys

from emicalc_main import *  # noqa: F401,F403
from emicalc_main import main  # noqa: F401

def emi(principal: float, annual_rate: float, months: int) -> float:
    """The equated monthly instalment. Handles a zero interest loan."""
    if months <= 0:
        raise ValueError("months must be at least 1")
    # DT-20261215-028: 3,000,000 months printed a 250,000-year loan as valid.
    if months > 1200:
        raise ValueError("months must be 1200 or less (100 years)")
    if principal < 0:
        raise ValueError("principal cannot be negative")
    # DT-20261215-027: a large rate raised an uncaught OverflowError.
    if not math.isfinite(annual_rate) or annual_rate < 0 or annual_rate > 100:
        raise ValueError("annual rate must be between 0 and 100 percent")
    monthly_rate = annual_rate / 12.0 / 100.0
    if monthly_rate == 0:
        return round(principal / months, 2)
    factor = (1 + monthly_rate) ** months
    return round(principal * monthly_rate * factor / (factor - 1), 2)


def amortise(principal: float, annual_rate: float, months: int):
    """Per month balance, and a per year roll-up."""
    payment = emi(principal, annual_rate, months)
    monthly_rate = annual_rate / 12.0 / 100.0
    balance = float(principal)
    rows = []
    year_interest = 0.0
    year_principal = 0.0

    for month in range(1, months + 1):
        interest = round(balance * monthly_rate, 2)
        principal_paid = round(min(payment - interest, balance), 2)
        balance = round(balance - principal_paid, 2)
        year_interest += interest
        year_principal += principal_paid
        if month % 12 == 0 or month == months:
            rows.append(
                {
                    "year": (month + 11) // 12,
                    "principal_paid": round(year_principal, 2),
                    "interest_paid": round(year_interest, 2),
                    "balance": max(balance, 0.0),
                }
            )
            year_interest = 0.0
            year_principal = 0.0
    return payment, rows


def summary(principal: float, annual_rate: float, months: int) -> dict:
    payment, rows = amortise(principal, annual_rate, months)
    total_payment = round(payment * months, 2)
    return {
        "principal": round(float(principal), 2),
        "annual_rate": annual_rate,
        "months": months,
        "emi": payment,
        "total_payment": total_payment,
        "total_interest": round(total_payment - float(principal), 2),
        "schedule": rows,
    }


def render(data: dict, show_schedule: bool) -> str:
    lines = [
        "loan        {0:>12,.2f} for {1} months at {2}%".format(
            data["principal"], data["months"], data["annual_rate"]
        ),
        "emi         {0:>12,.2f}".format(data["emi"]),
        "interest    {0:>12,.2f}".format(data["total_interest"]),
        "total       {0:>12,.2f}".format(data["total_payment"]),
    ]
    if show_schedule and data["schedule"]:
        lines.append("")
        lines.append("YEAR  PRINCIPAL PAID   INTEREST PAID      BALANCE")
        for row in data["schedule"]:
            lines.append(
                "{0:>4}  {1:>14,.2f}  {2:>13,.2f}  {3:>12,.2f}".format(
                    row["year"], row["principal_paid"], row["interest_paid"], row["balance"]
                )
            )
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="emicalc",
        description="Work out an EMI, the total interest, and a yearly repayment summary.",
    )
    parser.add_argument("principal", type=float, help="loan amount")
    parser.add_argument("-r", "--rate", type=float, default=0.0, help="annual interest rate in percent")
    parser.add_argument("-m", "--months", type=int, required=True, help="tenure in months")
    parser.add_argument("--schedule", action="store_true", help="show the year by year table")
    parser.add_argument("--json", action="store_true", help="print JSON")
    parser.add_argument("--version", action="version", version="emicalc 0.1.0")
    args = parser.parse_args(argv)

    try:
        data = summary(args.principal, args.rate, args.months)
    except ValueError as exc:
        print("emicalc: {0}".format(exc), file=sys.stderr)
        return 2

    if args.json:
        import json

        print(json.dumps(data, indent=2))
    else:
        print(render(data, args.schedule))
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
