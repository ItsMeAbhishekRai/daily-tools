"""Compatibility shim.

The real module is ``textfmt_main``, which is what gets installed and what gives
this tool a unique import name (DT-20261215-054). ``python src/main.py`` and
``python -m main`` keep working exactly as before.
"""
from __future__ import annotations

import sys

from textfmt_main import *  # noqa: F401,F403
from textfmt_main import main  # noqa: F401

MAX_INPUT_CHARS = 64_000_000


def normalise(text: str) -> str:
    """One newline style, no carriage returns, no trailing newline."""
    return text.replace("\r\n", "\n").replace("\r", "\n").rstrip("\n")


def clean(text: str, trim: bool = False, dedupe: bool = False, no_blank: bool = False,
          sort: bool = False, case: str = None, wrap_width: int = None) -> str:
    """Apply the requested cleanups in a fixed, reproducible order."""
    lines = normalise(text).split("\n")

    if trim:
        lines = [line.strip() for line in lines]
    if no_blank:
        lines = [line for line in lines if line.strip()]
    else:
        collapsed = []
        for line in lines:
            if line.strip() == "" and collapsed and collapsed[-1].strip() == "":
                continue
            collapsed.append(line)
        lines = collapsed
    if dedupe:
        seen = set()
        unique = []
        for line in lines:
            if line in seen:
                continue
            seen.add(line)
            unique.append(line)
        lines = unique
    if sort:
        lines = sorted(lines, key=lambda line: line.lower())
    if case:
        if case == "lower":
            lines = [line.lower() for line in lines]
        elif case == "upper":
            lines = [line.upper() for line in lines]
        elif case == "title":
            lines = [line.title() for line in lines]

    result = "\n".join(lines)
    if wrap_width:
        wrapped = []
        for line in result.split("\n"):
            while len(line) > wrap_width:
                cut = line.rfind(" ", 0, wrap_width)
                if cut <= 0:
                    cut = wrap_width
                wrapped.append(line[:cut].rstrip())
                line = line[cut:].lstrip()
            wrapped.append(line)
        result = "\n".join(wrapped)
    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="textfmt",
        description="Clean up pasted text: trim, dedupe, sort, collapse blank lines, wrap, change case.",
    )
    parser.add_argument("file", nargs="?", help="file to clean (default: stdin)")
    parser.add_argument("--trim", action="store_true", help="strip leading and trailing spaces")
    parser.add_argument("--dedupe", action="store_true", help="drop duplicate lines, keeping the first")
    parser.add_argument("--no-blank", action="store_true", help="remove blank lines entirely")
    parser.add_argument("--sort", action="store_true", help="sort lines, case-insensitively")
    parser.add_argument("--case", choices=["lower", "upper", "title"], help="change case")
    parser.add_argument("--wrap", type=int, metavar="N", help="wrap lines at N columns")
    parser.add_argument("--version", action="version", version="textfmt 0.1.0")
    args = parser.parse_args(argv)

    if args.file:
        try:
            with open(args.file, "r", encoding="utf-8", errors="replace") as handle:
                text = handle.read()
        except OSError as exc:
            print("textfmt: {0}".format(exc), file=sys.stderr)
            return 2
    else:
        text = sys.stdin.read()

    # DT-20261215-043: dedupe and sort need the whole input, so this tool cannot
    # stream. It now refuses an input it cannot hold instead of dying halfway.
    if len(text) > MAX_INPUT_CHARS:
        print("textfmt: input is {0:.0f} MB; this tool holds the text in memory and "
              "refuses anything over {1:.0f} MB".format(
                  len(text) / 1e6, MAX_INPUT_CHARS / 1e6), file=sys.stderr)
        return 2

    if args.wrap is not None and args.wrap < 10:
        print("textfmt: --wrap needs at least 10 columns", file=sys.stderr)
        return 2

    print(clean(text, args.trim, args.dedupe, args.no_blank, args.sort, args.case, args.wrap))
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
