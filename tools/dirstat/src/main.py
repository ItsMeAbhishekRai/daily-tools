"""Compatibility shim.

The real module is ``dirstat_main``, which is what gets installed and what gives
this tool a unique import name (DT-20261215-054). ``python src/main.py`` and
``python -m main`` keep working exactly as before.
"""
from __future__ import annotations

import sys

from dirstat_main import *  # noqa: F401,F403
from dirstat_main import main  # noqa: F401

def human(num: float) -> str:
    """Format a byte count the way du -h does."""
    num = float(num)
    for unit in ("B", "K", "M", "G", "T"):
        if abs(num) < 1024.0 or unit == "T":
            if unit == "B":
                return "{0:.0f}{1}".format(num, unit)
            return "{0:.1f}{1}".format(num, unit)
        num /= 1024.0
    return "{0:.1f}T".format(num)  # pragma: no cover


def dir_size(path: str, errors=None) -> int:
    """Total size of every regular file under ``path``, in bytes.

    DT-20261215-009: walk errors are collected instead of swallowed, so an
    unreadable folder can be reported instead of being shown as 0 bytes.
    """
    total = 0

    def onerror(err):
        if errors is not None:
            errors.append(err)

    for root, _dirs, files in os.walk(path, onerror=onerror):
        for name in files:
            try:
                total += os.lstat(os.path.join(root, name)).st_size
            except OSError:
                continue
    return total


def entry_size(path: str) -> int:
    """Size of one path: files are counted directly, folders recursively."""
    if os.path.islink(path) or not os.path.isdir(path):
        try:
            return os.lstat(path).st_size
        except OSError:
            return 0
    return dir_size(path)


def top_entries(path: str, limit: int = 10, errors=None):
    """The ``limit`` biggest entries inside ``path``, largest first."""
    try:
        names = sorted(os.listdir(path))
    except OSError as exc:
        if errors is not None:
            errors.append(exc)
        return []
    entries = []
    for name in names:
        full = os.path.join(path, name)
        entries.append((name, entry_size(full), os.path.isdir(full)))
    entries.sort(key=lambda item: item[1], reverse=True)
    return entries[:limit]


def bar(size: int, largest: int, width: int = 16) -> str:
    if largest <= 0:
        return " " * width
    filled = int(round(width * size / float(largest)))
    return "#" * max(filled, 0) + "-" * (width - max(filled, 0))


def render(path: str, limit: int = 10, errors=None) -> str:
    entries = top_entries(path, limit, errors)
    # DT-20261215-008: the headline figure is the folder total, not the sum of
    # the entries that happen to be displayed.
    total = dir_size(path, errors)
    largest = max([size for _name, size, _isdir in entries] or [0])
    try:
        count = len(os.listdir(path))
    except OSError:
        count = len(entries)
    lines = [
        "dirstat {0}  (top {1} of {2} entries, {3} total)".format(
            path, len(entries), count, human(total)),
        "",
    ]
    if not entries:
        lines.append("nothing readable here")
    if errors:
        lines.append("")
        lines.append("WARNING: {0} item(s) could not be read".format(len(errors)))
    if not entries:
        return "\n".join(lines)
    for name, size, is_dir in entries:
        lines.append(
            "{0} {1:>8}  {2}{3}".format(bar(size, largest), human(size), name, "/" if is_dir else "")
        )
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="dirstat",
        description="Where did the disk space go? Sizes of the biggest entries in a folder.",
    )
    parser.add_argument("path", nargs="?", default=".", help="folder to look at (default: .)")
    parser.add_argument("--top", type=int, default=10, metavar="N", help="how many entries (default: 10)")
    parser.add_argument("--version", action="version", version="dirstat 0.1.0")
    args = parser.parse_args(argv)

    if not os.path.isdir(args.path):
        print("dirstat: {0} is not a folder".format(args.path), file=sys.stderr)
        return 2
    if args.top < 1:
        print("dirstat: --top must be at least 1", file=sys.stderr)
        return 2
    errors = []
    print(render(args.path, args.top, errors))
    return 1 if errors else 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
