"""Compatibility shim.

The real module is ``jsonfmt_main``, which is what gets installed and what gives
this tool a unique import name (DT-20261215-054). ``python src/main.py`` and
``python -m main`` keep working exactly as before.
"""
from __future__ import annotations

import sys

from jsonfmt_main import *  # noqa: F401,F403
from jsonfmt_main import main  # noqa: F401

def parse(text: str):
    """Parse JSON and raise ValueError with a readable location on failure."""
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        lines = text.splitlines()
        snippet = ""
        if 0 <= exc.lineno - 1 < len(lines):
            snippet = lines[exc.lineno - 1]
        pointer = " " * max(exc.colno - 1, 0) + "^"
        raise ValueError(
            "invalid JSON at line {0}, column {1}: {2}\n{3}\n{4}".format(
                exc.lineno, exc.colno, exc.msg, snippet, pointer
            )
        )


def format_json(data, indent: int = 2, sort_keys: bool = False, minify: bool = False) -> str:
    if minify:
        return json.dumps(data, separators=(",", ":"), sort_keys=sort_keys, ensure_ascii=False)
    return json.dumps(data, indent=indent, sort_keys=sort_keys, ensure_ascii=False)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="jsonfmt",
        description="Format, minify or validate JSON. Errors show the line and column.",
    )
    parser.add_argument("file", nargs="?", help="JSON file (default: stdin)")
    parser.add_argument("-i", "--indent", type=int, default=2, help="indent width (default: 2)")
    parser.add_argument("--minify", action="store_true", help="write it on one line")
    parser.add_argument("--sort-keys", action="store_true", help="sort object keys")
    parser.add_argument("--validate", action="store_true", help="check only, print nothing")
    parser.add_argument("--version", action="version", version="jsonfmt 0.1.0")
    args = parser.parse_args(argv)

    if args.file:
        try:
            with open(args.file, "r", encoding="utf-8") as handle:
                text = handle.read()
        except OSError as exc:
            print("jsonfmt: {0}".format(exc), file=sys.stderr)
            return 2
    else:
        text = sys.stdin.read()

    if args.indent < 0:
        print("jsonfmt: --indent cannot be negative", file=sys.stderr)
        return 2
    # DT-20261215-041: --indent 200000 produced 800 KB from an 11-byte document.
    if args.indent > 16:
        print("jsonfmt: --indent must be 16 or less", file=sys.stderr)
        return 2

    try:
        data = parse(text)
    except ValueError as exc:
        print("jsonfmt: {0}".format(exc), file=sys.stderr)
        return 1

    if args.validate:
        print("jsonfmt: valid", file=sys.stderr)
        return 0

    print(format_json(data, args.indent, args.sort_keys, args.minify))
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
