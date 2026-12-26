"""taxcalc - estimate Indian income tax under the old and new regimes, side by side.

Pure arithmetic on the income and deductions you type in. The built-in slab
data is for FY 2025-26 (AY 2026-27); tax rates change with each Finance Act, so
pass ``--slabs FILE`` with your own JSON to use another year's numbers. Nothing
is fetched, nothing is written, and the result is an estimate, not tax advice.
"""
from __future__ import annotations

import argparse
import json
import sys

__version__ = "0.1.0"

MAX_AMOUNT = 10 ** 12          # Rs 10 lakh crore - anything larger is a typo
MAX_SLABS_BYTES = 256 * 1024   # a slabs file is a few hundred bytes, never more
REGIME_KEYS = ("old", "new")

# Resident individual below 60, no special surcharge cases. Figures from the
# Finance Act 2025 (FY 2025-26, AY 2026-27). Verify before relying on them.
DEFAULT_SLABS = {
    "label": "FY 2025-26 (AY 2026-27)",
    "cess_rate": 0.04,
    "regimes": {
        "old": {
            "slabs": [
                [250000, 0.00],
                [500000, 0.05],
                [1000000, 0.20],
                [None, 0.30],
            ],
            "standard_deduction": 50000,
            "allows_deductions": True,
            "rebate": {"limit": 500000, "max": 12500, "marginal_relief": False},
            "surcharge": [
                [5000000, 0.10],
                [10000000, 0.15],
                [20000000, 0.25],
                [50000000, 0.37],
            ],
            "max_surcharge": 0.37,
        },
        "new": {
            "slabs": [
                [400000, 0.00],
                [800000, 0.05],
                [1200000, 0.10],
                [1600000, 0.15],
                [2000000, 0.20],
                [2400000, 0.25],
                [None, 0.30],
            ],
            "standard_deduction": 75000,
            "allows_deductions": False,
            "rebate": {"limit": 1200000, "max": 60000, "marginal_relief": True},
            "surcharge": [
                [5000000, 0.10],
                [10000000, 0.15],
                [20000000, 0.25],
            ],
            "max_surcharge": 0.25,
        },
    },
}


class TaxError(Exception):
    """Bad input: the tool prints the message and exits 2."""


# --- input parsing ----------------------------------------------------------

def parse_amount(text: str, what: str = "amount") -> float:
    """Parse a rupee amount like 1500000, 15,00,000 or 1_500_000."""
    raw = str(text).strip().replace(",", "").replace("_", "").replace(" ", "")
    if not raw:
        raise TaxError("{0} is empty".format(what))
    try:
        value = float(raw)
    except ValueError:
        raise TaxError("{0} must be a number, got {1!r}".format(what, text))
    if value != value or value in (float("inf"), float("-inf")):
        raise TaxError("{0} must be a finite number".format(what))
    if value < 0:
        raise TaxError("{0} cannot be negative".format(what))
    if value > MAX_AMOUNT:
        raise TaxError("{0} is too large (limit Rs 10 lakh crore)".format(what))
    return value


def _number(value, what: str, low=None, high=None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TaxError("slabs: {0} must be a number".format(what))
    value = float(value)
    if value != value or value in (float("inf"), float("-inf")):
        raise TaxError("slabs: {0} must be finite".format(what))
    if low is not None and value < low:
        raise TaxError("slabs: {0} must be at least {1}".format(what, low))
    if high is not None and value > high:
        raise TaxError("slabs: {0} must be at most {1}".format(what, high))
    return value


def validate_slabs(data) -> dict:
    """Check a slabs document and fill in the optional fields.

    Every slab table ends with [null, rate] for the top bracket, so the table
    cannot be open-ended by accident. Limits must strictly increase.
    """
    if not isinstance(data, dict):
        raise TaxError("slabs: the file must hold a JSON object")
    label = data.get("label", "custom slabs")
    if not isinstance(label, str) or not label.strip():
        raise TaxError("slabs: label must be a non-empty string")
    cess = _number(data.get("cess_rate", 0.04), "cess_rate", 0.0, 1.0)
    regimes = data.get("regimes")
    if not isinstance(regimes, dict):
        raise TaxError("slabs: regimes must be an object with 'old' and 'new'")
    missing = [key for key in REGIME_KEYS if key not in regimes]
    if missing:
        raise TaxError("slabs: regimes is missing: {0}".format(", ".join(missing)))
    out_regimes = {}
    for key in REGIME_KEYS:
        regime = regimes[key]
        if not isinstance(regime, dict):
            raise TaxError("slabs: regimes.{0} must be an object".format(key))
        slabs = regime.get("slabs")
        if not isinstance(slabs, list) or not slabs:
            raise TaxError("slabs: regimes.{0}.slabs must be a non-empty list".format(key))
        clean_slabs = []
        previous = 0.0
        for index, pair in enumerate(slabs):
            if not isinstance(pair, list) or len(pair) != 2:
                raise TaxError(
                    "slabs: regimes.{0}.slabs[{1}] must be [upper, rate]".format(key, index))
            upper, rate = pair
            if upper is None:
                if index != len(slabs) - 1:
                    raise TaxError(
                        "slabs: regimes.{0}.slabs[{1}] has a null upper limit before the end"
                        .format(key, index))
            else:
                upper = _number(upper, "regimes.{0}.slabs[{1}] upper".format(key, index), 0.0)
                if upper <= previous:
                    raise TaxError(
                        "slabs: regimes.{0}.slabs[{1}] upper limit must increase".format(key, index))
                previous = upper
            rate = _number(rate, "regimes.{0}.slabs[{1}] rate".format(key, index), 0.0, 1.0)
            clean_slabs.append([upper, rate])
        if clean_slabs[-1][0] is not None:
            raise TaxError(
                "slabs: regimes.{0}.slabs must end with [null, rate]".format(key))
        rebate = regime.get("rebate", {})
        if not isinstance(rebate, dict):
            raise TaxError("slabs: regimes.{0}.rebate must be an object".format(key))
        clean_rebate = {
            "limit": _number(rebate.get("limit", 0), "regimes.{0}.rebate.limit".format(key), 0.0),
            "max": _number(rebate.get("max", 0), "regimes.{0}.rebate.max".format(key), 0.0),
            "marginal_relief": bool(rebate.get("marginal_relief", False)),
        }
        surcharge = regime.get("surcharge", [])
        if not isinstance(surcharge, list):
            raise TaxError("slabs: regimes.{0}.surcharge must be a list".format(key))
        clean_surcharge = []
        previous = -1.0
        for index, pair in enumerate(surcharge):
            if not isinstance(pair, list) or len(pair) != 2:
                raise TaxError(
                    "slabs: regimes.{0}.surcharge[{1}] must be [threshold, rate]".format(key, index))
            threshold = _number(
                pair[0], "regimes.{0}.surcharge[{1}] threshold".format(key, index), 0.0)
            if threshold <= previous:
                raise TaxError(
                    "slabs: regimes.{0}.surcharge[{1}] threshold must increase".format(key, index))
            previous = threshold
            rate = _number(
                pair[1], "regimes.{0}.surcharge[{1}] rate".format(key, index), 0.0, 1.0)
            clean_surcharge.append([threshold, rate])
        max_surcharge = _number(
            regime.get("max_surcharge", clean_surcharge[-1][1] if clean_surcharge else 0.0),
            "regimes.{0}.max_surcharge".format(key), 0.0, 1.0)
        out_regimes[key] = {
            "slabs": clean_slabs,
            "standard_deduction": _number(
                regime.get("standard_deduction", 0),
                "regimes.{0}.standard_deduction".format(key), 0.0),
            "allows_deductions": bool(regime.get("allows_deductions", key == "old")),
            "rebate": clean_rebate,
            "surcharge": clean_surcharge,
            "max_surcharge": max_surcharge,
        }
    return {"label": label.strip(), "cess_rate": cess, "regimes": out_regimes}


def load_slabs(path: str) -> dict:
    """Read and validate a slabs JSON file, bounded in size."""
    try:
        with open(path, "rb") as handle:
            raw = handle.read(MAX_SLABS_BYTES + 1)
    except OSError as exc:
        raise TaxError("cannot read slabs file: {0}".format(exc.strerror or exc))
    if len(raw) > MAX_SLABS_BYTES:
        raise TaxError("slabs file is larger than {0} bytes".format(MAX_SLABS_BYTES))
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise TaxError("slabs file is not valid JSON: {0}".format(exc))
    return validate_slabs(data)


# --- the arithmetic ---------------------------------------------------------

def slab_tax(taxable: float, slabs) -> float:
    """Tax from a slab table of [upper_limit, rate] pairs (last upper is None)."""
    tax = 0.0
    lower = 0.0
    for upper, rate in slabs:
        top = taxable if upper is None else min(taxable, upper)
        if top > lower:
            tax += (top - lower) * rate
        if upper is None or taxable <= upper:
            break
        lower = upper
    return tax


def tax_after_rebate(taxable: float, regime: dict):
    """Return (tax after section 87A rebate, rebate amount).

    With marginal relief, income just over the rebate limit pays only the
    amount above the limit instead of jumping to the full slab tax.
    """
    tax = slab_tax(taxable, regime["slabs"])
    rebate = regime["rebate"]
    limit = rebate["limit"]
    if limit > 0 and taxable <= limit:
        given = min(tax, rebate["max"])
        return tax - given, given
    if rebate["marginal_relief"] and limit > 0 and taxable > limit:
        excess = taxable - limit
        if tax > excess:
            return excess, 0.0
    return tax, 0.0


def surcharge_rate(taxable: float, regime: dict) -> float:
    """The surcharge rate that applies at this taxable income, 0 if none."""
    rate = 0.0
    for threshold, value in regime["surcharge"]:
        if taxable > threshold:
            rate = value
    return min(rate, regime["max_surcharge"])


def surcharge_on(tax_after: float, taxable: float, regime: dict) -> float:
    """Surcharge on the tax, with marginal relief at each threshold."""
    rate = surcharge_rate(taxable, regime)
    if rate <= 0:
        return 0.0
    surcharge = tax_after * rate
    threshold = max(t for t, _ in regime["surcharge"] if taxable > t)
    base_tax, _ = tax_after_rebate(threshold, regime)
    base_surcharge = base_tax * surcharge_rate(threshold, regime)
    allowed = base_tax + base_surcharge + (taxable - threshold)
    if tax_after + surcharge > allowed:
        surcharge = max(0.0, allowed - tax_after)
    return surcharge


def compute_regime(income: float, deductions: float, salaried: bool,
                   regime: dict, cess_rate: float) -> dict:
    """Every line of the tax bill for one regime."""
    standard = min(regime["standard_deduction"], income) if salaried else 0.0
    other = 0.0
    if regime["allows_deductions"]:
        other = min(deductions, max(0.0, income - standard))
    taxable = max(0.0, income - standard - other)
    tax_before = slab_tax(taxable, regime["slabs"])
    tax_after, rebate = tax_after_rebate(taxable, regime)
    surcharge = surcharge_on(tax_after, taxable, regime)
    cess = (tax_after + surcharge) * cess_rate
    total = tax_after + surcharge + cess
    return {
        "gross_income": round(income, 2),
        "standard_deduction": round(standard, 2),
        "other_deductions": round(other, 2),
        "taxable_income": round(taxable, 2),
        "tax_before_rebate": round(tax_before, 2),
        "rebate": round(rebate, 2),
        "tax_after_rebate": round(tax_after, 2),
        "surcharge": round(surcharge, 2),
        "cess": round(cess, 2),
        "total_tax": round(total, 2),
        "effective_rate": round(total / income, 6) if income else 0.0,
        "monthly_tax": round(total / 12, 2),
    }


def compare(income: float, deductions: float, salaried: bool, slabs: dict) -> dict:
    """Compute both regimes and say which is cheaper."""
    results = {
        key: compute_regime(income, deductions, salaried,
                            slabs["regimes"][key], slabs["cess_rate"])
        for key in REGIME_KEYS
    }
    old_total = results["old"]["total_tax"]
    new_total = results["new"]["total_tax"]
    if abs(old_total - new_total) < 0.01:
        cheaper, savings = "tie", 0.0
    elif new_total < old_total:
        cheaper, savings = "new", round(old_total - new_total, 2)
    else:
        cheaper, savings = "old", round(new_total - old_total, 2)
    return {
        "slabs_label": slabs["label"],
        "income": round(income, 2),
        "salaried": bool(salaried),
        "deductions_claimed": round(deductions, 2),
        "regimes": results,
        "cheaper": cheaper,
        "savings": savings,
    }


# --- output -----------------------------------------------------------------

def format_inr(value: float, decimals: int = 0) -> str:
    """Indian grouping: 15,00,000 and 1,23,45,678 (last 3 digits, then 2s)."""
    negative = value < 0
    text = "{0:.{1}f}".format(abs(value), decimals)
    whole, _, fraction = text.partition(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        whole = ",".join(groups + [tail])
    result = whole + ("." + fraction if fraction else "")
    return ("-" if negative else "") + result


def render_table(report: dict, deductions_claimed: float) -> str:
    """The side-by-side text report."""
    old = report["regimes"]["old"]
    new = report["regimes"]["new"]
    rows = [
        ("Gross income", "gross_income", 0),
        ("Standard deduction", "standard_deduction", 0),
        ("Other deductions", "other_deductions", 0),
        ("Taxable income", "taxable_income", 0),
        ("Tax before rebate", "tax_before_rebate", 0),
        ("Rebate 87A", "rebate", 0),
        ("Tax after rebate", "tax_after_rebate", 0),
        ("Surcharge", "surcharge", 0),
        ("Cess", "cess", 0),
        ("Total tax", "total_tax", 0),
    ]
    lines = [
        "taxcalc - income tax estimate, {0}".format(report["slabs_label"]),
        "Salaried: {0} | Deductions claimed: Rs {1} (old regime only)".format(
            "yes" if report["salaried"] else "no", format_inr(deductions_claimed)),
        "",
        "{0:<22}{1:>18}{2:>18}".format("Item", "Old regime", "New regime"),
        "-" * 58,
    ]
    for label, key, _ in rows:
        lines.append("{0:<22}{1:>18}{2:>18}".format(
            label, format_inr(old[key]), format_inr(new[key])))
    lines.append("{0:<22}{1:>18}{2:>18}".format(
        "Effective rate", "{0:.1f}%".format(old["effective_rate"] * 100),
        "{0:.1f}%".format(new["effective_rate"] * 100)))
    lines.append("{0:<22}{1:>18}{2:>18}".format(
        "Monthly tax", format_inr(old["monthly_tax"]), format_inr(new["monthly_tax"])))
    lines.append("-" * 58)
    if report["cheaper"] == "tie":
        lines.append("Both regimes cost the same.")
    else:
        lines.append("{0} regime is cheaper by Rs {1} a year.".format(
            report["cheaper"].capitalize(), format_inr(report["savings"])))
    lines.append("Estimate only, not tax advice. Check the current Finance Act.")
    return "\n".join(lines)


# --- command line -----------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="taxcalc",
        description="Estimate Indian income tax under the old and new regimes, side by side.",
    )
    parser.add_argument("--income", required=True,
                        help="gross annual income in rupees, e.g. 1500000")
    parser.add_argument("--deductions", default="0",
                        help="old-regime deductions such as 80C, 80D and HRA (default 0)")
    parser.add_argument("--salaried", action="store_true",
                        help="apply the salaried standard deduction")
    parser.add_argument("--slabs", metavar="FILE",
                        help="JSON file with your own slabs and rates (default: FY 2025-26)")
    parser.add_argument("--json", action="store_true", help="print machine-readable JSON")
    parser.add_argument("--version", action="version", version="taxcalc " + __version__)
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        income = parse_amount(args.income, "income")
        deductions = parse_amount(args.deductions, "deductions")
        slabs = load_slabs(args.slabs) if args.slabs else validate_slabs(DEFAULT_SLABS)
    except TaxError as exc:
        print("taxcalc: {0}".format(exc), file=sys.stderr)
        return 2
    report = compare(income, deductions, args.salaried, slabs)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(render_table(report, deductions))
    return 0


if __name__ == "__main__":
    sys.exit(main())
