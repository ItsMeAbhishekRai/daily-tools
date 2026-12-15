"""dirstat - find out what is eating your disk."""
from __future__ import annotations

import argparse
import os
import sys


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


def dir_size(path: str) -> int:
    """Total size of every regular file under ``path``, in bytes."""
    total = 0
    for root, _dirs, files in os.walk(path, onerror=lambda err: None):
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


def top_entries(path: str, limit: int = 10):
    """The ``limit`` biggest entries inside ``path``, largest first."""
    try:
        names = sorted(os.listdir(path))
    except OSError:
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


def render(path: str, limit: int = 10) -> str:
    entries = top_entries(path, limit)
    total = sum(size for _name, size, _isdir in entries)
    largest = max([size for _name, size, _isdir in entries] or [0])
    lines = ["dirstat {0}  ({1} in {2} entries)".format(path, human(total), len(entries)), ""]
    if not entries:
        lines.append("nothing readable here")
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
    print(render(args.path, args.top))
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
