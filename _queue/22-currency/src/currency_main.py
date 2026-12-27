"""currency - convert between currencies from a rates file you control, offline.

Every rate comes from one JSON file that you keep and update yourself. Nothing
is fetched, no API key is used, and no file is written: the rates file is the
only thing this tool reads (or stdin, with ``--rates -``).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

# Bounds so a hostile or broken file cannot exhaust memory or CPU.
MAX_RATES_BYTES = 256 * 1024
MAX_CURRENCIES = 1000
MAX_AMOUNT = Decimal("1000000000000000000")  # 10^18
MAX_RATE = Decimal("1000000000000000")  # 10^15
MIN_RATE = Decimal("0.000000000000001")  # 10^-15
MAX_RESULT = Decimal("1e24")

CENT = Decimal("0.01")
CODE_RE = re.compile(r"^[A-Za-z]{3}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
AMOUNT_RE = re.compile(r"^\d+(?:\.\d+)?$")
WRAPPED_KEYS = {"rates", "base", "date"}


class CurrencyError(Exception):
    """A rates file, an amount or a currency code could not be used."""


# --- the rates file ---------------------------------------------------------

def _no_duplicate_keys(pairs):
    """JSON object hook that refuses a key written twice (json keeps the last)."""
    seen = {}
    for key, value in pairs:
        if key in seen:
            raise CurrencyError("duplicate key {0!r} in the rates file".format(key))
        seen[key] = value
    return seen


def _reject_constant(token):
    """Refuse NaN / Infinity, which Python's json accepts but a rate cannot be."""
    raise CurrencyError("non-finite number {0!r} in the rates file".format(token))


def _check_date(value):
    if not isinstance(value, str) or not DATE_RE.match(value):
        raise CurrencyError(
            "date must be a string like 2026-12-26, got {0!r}".format(value)
        )
    try:
        date.fromisoformat(value)
    except ValueError:
        raise CurrencyError("date {0!r} is not a real calendar date".format(value))
    return value


def parse_rates(data) -> dict:
    """Validate the decoded JSON and return {base, date, rates}.

    Two shapes are accepted:

        {"base": "USD", "date": "2026-12-26", "rates": {"USD": 1, "INR": 84.2}}

        {"USD": 1, "INR": 84.2}

    Codes are three letters and case-insensitive. Every rate must be a positive
    finite JSON number: no strings, no booleans, no zero, no negatives.
    """
    if not isinstance(data, dict) or not data:
        raise CurrencyError("the rates file must be a JSON object")

    base = None
    day = None
    if "rates" in data:
        unknown = sorted(set(data) - WRAPPED_KEYS)
        if unknown:
            raise CurrencyError(
                "unknown key(s) in the rates file: {0} (allowed: base, date, rates)".format(
                    ", ".join(unknown)
                )
            )
        raw = data["rates"]
        if not isinstance(raw, dict):
            raise CurrencyError("'rates' must be an object of currency code -> rate")
        if "date" in data and data["date"] is not None:
            day = _check_date(data["date"])
        if "base" in data and data["base"] is not None:
            if not isinstance(data["base"], str) or not CODE_RE.match(data["base"]):
                raise CurrencyError(
                    "base must be a three-letter currency code, got {0!r}".format(data["base"])
                )
            base = data["base"].upper()
    else:
        raw = data

    rates = {}
    for code, value in raw.items():
        if not isinstance(code, str) or not CODE_RE.match(code):
            raise CurrencyError(
                "bad currency code {0!r}: expected three letters like USD".format(code)
            )
        key = code.upper()
        if key in rates:
            raise CurrencyError(
                "currency {0} appears twice (codes are case-insensitive)".format(key)
            )
        if isinstance(value, bool) or not isinstance(value, Decimal):
            raise CurrencyError(
                "rate for {0} must be a JSON number, got {1}".format(key, type(value).__name__)
            )
        if not value.is_finite() or value <= 0:
            raise CurrencyError("rate for {0} must be a positive finite number".format(key))
        if value > MAX_RATE or value < MIN_RATE:
            raise CurrencyError(
                "rate for {0} is out of range: must be between {1} and {2}".format(
                    key, MIN_RATE, MAX_RATE
                )
            )
        rates[key] = value
        if len(rates) > MAX_CURRENCIES:
            raise CurrencyError(
                "more than {0} currencies in one rates file - refusing".format(MAX_CURRENCIES)
            )

    if not rates:
        raise CurrencyError("the rates file lists no currencies")
    if base is not None and base not in rates:
        raise CurrencyError(
            "base {0} is not in the rates object - add it with rate 1".format(base)
        )
    return {"base": base, "date": day, "rates": rates}


def read_rates(path) -> dict:
    """Read and validate a rates file, or stdin when path is '-'."""
    if path == "-":
        stream = getattr(sys.stdin, "buffer", sys.stdin)
        data = stream.read(MAX_RATES_BYTES + 1)
        if isinstance(data, str):
            data = data.encode("utf-8", "replace")
    else:
        try:
            with open(path, "rb") as handle:
                data = handle.read(MAX_RATES_BYTES + 1)
        except OSError as exc:
            raise CurrencyError(
                "cannot read rates file {0}: {1}".format(path, exc.strerror or exc)
            )
    if len(data) > MAX_RATES_BYTES:
        raise CurrencyError(
            "rates file is larger than {0} bytes - refusing".format(MAX_RATES_BYTES)
        )
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise CurrencyError("rates file is not valid UTF-8")
    try:
        decoded = json.loads(
            text,
            parse_float=Decimal,
            parse_int=Decimal,
            parse_constant=_reject_constant,
            object_pairs_hook=_no_duplicate_keys,
        )
    except CurrencyError:
        raise
    except ValueError as exc:
        raise CurrencyError("rates file is not valid JSON: {0}".format(exc))
    result = parse_rates(decoded)
    result["source"] = path
    return result


# --- amounts and codes ------------------------------------------------------

def parse_amount(text) -> Decimal:
    """A non-negative amount, digits and an optional decimal point only."""
    if not isinstance(text, str) or not text.strip():
        raise CurrencyError("amount is empty")
    cleaned = text.strip()
    if len(cleaned) > 40:
        raise CurrencyError("amount is too long (at most 40 characters)")
    if cleaned.startswith("-"):
        raise CurrencyError("amount must be zero or positive, got {0!r}".format(cleaned))
    if not AMOUNT_RE.match(cleaned):
        raise CurrencyError(
            "amount must be a plain number like 100 or 1250.50, got {0!r}".format(cleaned)
        )
    try:
        amount = Decimal(cleaned)
    except InvalidOperation:
        raise CurrencyError("amount {0!r} is not a number".format(cleaned))
    if amount > MAX_AMOUNT:
        raise CurrencyError("amount is larger than {0} - refusing".format(MAX_AMOUNT))
    return amount


def normalise_code(text) -> str:
    if not isinstance(text, str) or not CODE_RE.match(text.strip()):
        raise CurrencyError(
            "bad currency code {0!r}: expected three letters like USD".format(text)
        )
    return text.strip().upper()


def known_currencies(rates: dict, limit: int = 12) -> str:
    codes = sorted(rates)
    shown = ", ".join(codes[:limit])
    if len(codes) > limit:
        shown += ", ... ({0} more)".format(len(codes) - limit)
    return shown


def check_known(code: str, rates: dict) -> str:
    if code not in rates:
        raise CurrencyError(
            "unknown currency {0} - the rates file has: {1}".format(
                code, known_currencies(rates)
            )
        )
    return code


def convert(amount: Decimal, source: str, target: str, rates: dict):
    """Return (result, rate) as Decimals rounded half-up to two places."""
    rate = rates[target] / rates[source]
    raw = amount * rate
    if raw > MAX_RESULT:
        raise CurrencyError("the converted amount is larger than {0} - refusing".format(MAX_RESULT))
    try:
        result = raw.quantize(CENT, rounding=ROUND_HALF_UP)
    except InvalidOperation:
        raise CurrencyError("the converted amount could not be represented")
    return result, rate


# --- output -----------------------------------------------------------------

def group_thousands(digits: str) -> str:
    parts = []
    while len(digits) > 3:
        parts.insert(0, digits[-3:])
        digits = digits[:-3]
    parts.insert(0, digits)
    return ",".join(parts)


def group_indian(digits: str) -> str:
    """Indian digit grouping: 12,34,567 rather than 1,234,567."""
    if len(digits) <= 3:
        return digits
    head, tail = digits[:-3], digits[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return ",".join(parts + [tail])


def format_amount(value: Decimal, code: str) -> str:
    """Two decimal places, grouped the way the currency is written."""
    rounded = value.quantize(CENT, rounding=ROUND_HALF_UP)
    text = "{0:f}".format(rounded)
    sign = "-" if text.startswith("-") else ""
    if sign:
        text = text[1:]
    whole, _, frac = text.partition(".")
    grouped = group_indian(whole) if code == "INR" else group_thousands(whole)
    return "{0}{1}.{2}".format(sign, grouped, frac or "00")


def format_rate(rate: Decimal) -> str:
    text = "{0:.6f}".format(rate).rstrip("0").rstrip(".")
    return text or "0"


def describe(info: dict) -> str:
    source = info.get("source") or "rates"
    bits = []
    if info.get("date"):
        bits.append("dated " + info["date"])
    if info.get("base"):
        bits.append("base " + info["base"])
    if not bits:
        bits.append("no date, no base")
    return "{0} ({1})".format(source, ", ".join(bits))


def plain(value: Decimal) -> str:
    return "{0:f}".format(value.quantize(CENT, rounding=ROUND_HALF_UP))


def report_conversion(info, amount, source, target, result, rate, as_json):
    if as_json:
        return json.dumps({
            "source_file": info.get("source"),
            "amount": plain(amount),
            "from": source,
            "to": target,
            "rate": format_rate(rate),
            "result": plain(result),
            "rates_date": info.get("date"),
            "base": info.get("base"),
        }, indent=2)
    return "\n".join([
        "{0} {1} = {2} {3}".format(format_amount(amount, source), source,
                                    format_amount(result, target), target),
        "rate: 1 {0} = {1} {2}".format(source, format_rate(rate), target),
        "rates: {0}".format(describe(info)),
    ])


def report_all(info, amount, source, results, as_json):
    if as_json:
        return json.dumps({
            "source_file": info.get("source"),
            "amount": plain(amount),
            "from": source,
            "rates_date": info.get("date"),
            "base": info.get("base"),
            "results": [
                {"to": code, "rate": format_rate(rate), "result": plain(value)}
                for code, value, rate in results
            ],
        }, indent=2)
    lines = [
        "{0} {1} in every currency in {2}:".format(
            format_amount(amount, source), source, describe(info)
        )
    ]
    for code, value, _rate in results:
        lines.append("  {0}  {1:>18}".format(code, format_amount(value, code)))
    return "\n".join(lines)


def report_list(info, as_json):
    rates = info["rates"]
    if as_json:
        return json.dumps({
            "source_file": info.get("source"),
            "rates_date": info.get("date"),
            "base": info.get("base"),
            "rates": {code: format_rate(rates[code]) for code in sorted(rates)},
        }, indent=2)
    lines = [
        "{0}: {1} currencies, {2}".format(
            info.get("source") or "rates", len(rates), describe(info).split("(", 1)[-1].rstrip(")")
        )
    ]
    for code in sorted(rates):
        lines.append("  {0}  {1:>16}".format(code, format_rate(rates[code])))
    return "\n".join(lines)


# --- command line -----------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="currency",
        description="Convert between currencies from a rates file you keep. "
                    "Offline: no network, no API key, nothing written.",
    )
    parser.add_argument("amount", nargs="?", help="amount to convert, e.g. 100 or 1250.50")
    parser.add_argument("source", nargs="?", help="currency to convert from, e.g. USD")
    parser.add_argument("target", nargs="?", help="currency to convert to, e.g. INR")
    parser.add_argument("--rates", default="rates.json", metavar="FILE",
                        help="JSON rates file (default: rates.json; '-' reads stdin)")
    parser.add_argument("--list", action="store_true",
                        help="list the currencies and rates in the file")
    parser.add_argument("--all", action="store_true",
                        help="convert the amount into every currency in the file")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    return parser


def run(args) -> int:
    info = read_rates(args.rates)
    rates = info["rates"]

    if args.list:
        if args.amount or args.source or args.target:
            raise CurrencyError("--list takes no amount, source or target")
        print(report_list(info, args.json))
        return 0

    if args.all:
        if not args.amount or not args.source:
            raise CurrencyError("--all needs an amount and a source currency")
        if args.target:
            raise CurrencyError("--all converts into every currency - do not give a target")
        amount = parse_amount(args.amount)
        source = check_known(normalise_code(args.source), rates)
        results = []
        for code in sorted(rates):
            value, rate = convert(amount, source, code, rates)
            results.append((code, value, rate))
        print(report_all(info, amount, source, results, args.json))
        return 0

    missing = [name for name, value in (("amount", args.amount), ("source", args.source),
                                        ("target", args.target)) if not value]
    if missing:
        raise CurrencyError("missing: {0} - usage: currency AMOUNT FROM TO [--rates FILE]"
                            .format(", ".join(missing)))
    amount = parse_amount(args.amount)
    source = check_known(normalise_code(args.source), rates)
    target = check_known(normalise_code(args.target), rates)
    result, rate = convert(amount, source, target, rates)
    print(report_conversion(info, amount, source, target, result, rate, args.json))
    return 0


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return run(args)
    except CurrencyError as exc:
        print("currency: {0}".format(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
