"""unitconv - convert length, mass, temperature, data and time units."""
from __future__ import annotations

import argparse
import sys

LENGTH = {
    "mm": 0.001, "cm": 0.01, "m": 1.0, "km": 1000.0,
    "in": 0.0254, "ft": 0.3048, "yd": 0.9144, "mi": 1609.344,
}
MASS = {"mg": 1e-6, "g": 0.001, "kg": 1.0, "t": 1000.0, "oz": 0.028349523125, "lb": 0.45359237}
DATA = {
    "B": 1.0, "KB": 1e3, "MB": 1e6, "GB": 1e9, "TB": 1e12,
    "KiB": 1024.0, "MiB": 1024.0 ** 2, "GiB": 1024.0 ** 3,
}
TIME = {"ms": 0.001, "s": 1.0, "min": 60.0, "h": 3600.0, "day": 86400.0}
TEMPERATURE = {"c", "f", "k"}

TABLES = {"length": LENGTH, "mass": MASS, "data": DATA, "time": TIME}


def find_table(unit: str):
    """The conversion table that contains ``unit``, or None for temperature."""
    unit = unit.strip()
    if unit.lower() in TEMPERATURE:
        return "temperature"
    for name, table in TABLES.items():
        for key in table:
            if key == unit or key.lower() == unit.lower():
                return name
    return None


def to_celsius(value: float, unit: str) -> float:
    unit = unit.lower()
    if unit == "c":
        return value
    if unit == "f":
        return (value - 32) * 5.0 / 9.0
    if unit == "k":
        return value - 273.15
    raise ValueError("unknown temperature unit {0!r}".format(unit))


def from_celsius(value: float, unit: str) -> float:
    unit = unit.lower()
    if unit == "c":
        return value
    if unit == "f":
        return value * 9.0 / 5.0 + 32
    if unit == "k":
        return value + 273.15
    raise ValueError("unknown temperature unit {0!r}".format(unit))


def convert(value: float, source: str, target: str):
    """Return (result, note) where note explains the factor that was used."""
    source_table = find_table(source)
    target_table = find_table(target)
    if source_table is None:
        raise ValueError("unknown unit {0!r}".format(source))
    if target_table is None:
        raise ValueError("unknown unit {0!r}".format(target))
    if source_table != target_table:
        raise ValueError("{0} is {1} and {2} is {3}".format(source, source_table, target, target_table))

    if source_table == "temperature":
        result = from_celsius(to_celsius(value, source), target)
        return result, "temperature formula, via Celsius"

    table = TABLES[source_table]
    source_key = source if source in table else source.lower()
    target_key = target if target in table else target.lower()
    factor = table[source_key] / table[target_key]
    return value * factor, "1 {0} = {1:g} {2}".format(source, factor, target)


def listing() -> str:
    lines = []
    for name, table in TABLES.items():
        lines.append("{0:<12}{1}".format(name, " ".join(sorted(table))))
    lines.append("{0:<12}{1}".format("temperature", "c f k"))
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="unitconv",
        description="Convert length, mass, temperature, data and time units.",
    )
    parser.add_argument("value", nargs="?", type=float, help="the number to convert")
    parser.add_argument("source", nargs="?", help="unit to convert from")
    parser.add_argument("target", nargs="?", help="unit to convert to")
    parser.add_argument("--list", action="store_true", help="show every supported unit")
    parser.add_argument("--version", action="version", version="unitconv 0.1.0")
    args = parser.parse_args(argv)

    if args.list:
        print(listing())
        return 0
    if args.value is None or not args.source or not args.target:
        parser.error("give a value, a source unit and a target unit, or use --list")

    try:
        result, note = convert(args.value, args.source, args.target)
    except ValueError as exc:
        print("unitconv: {0}".format(exc), file=sys.stderr)
        return 2

    print("{0:g} {1} = {2:g} {3}".format(args.value, args.source, result, args.target))
    print(note)
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
