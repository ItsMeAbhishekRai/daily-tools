"""Compatibility shim.

The real module is ``dupfind_main``, which is what gets installed and what gives
this tool a unique import name (DT-20261215-054). ``python src/main.py`` and
``python -m main`` keep working exactly as before.
"""
from __future__ import annotations

import sys

from dupfind_main import *  # noqa: F401,F403
from dupfind_main import main  # noqa: F401


def sha256_of(path: str, chunk: int = CHUNK) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            block = handle.read(chunk)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def walk_files(root: str, min_size: int = 1, errors=None):
    """Yield every regular file under ``root`` at least ``min_size`` bytes.

    DT-20261215-044: walk errors are collected so an unreadable tree is visible
    instead of silently shrinking the result.
    """

    def onerror(err):
        if errors is not None:
            errors.append(err)

    for folder, _dirs, files in os.walk(root, onerror=onerror):
        for name in files:
            path = os.path.join(folder, name)
            try:
                if os.path.islink(path) or not os.path.isfile(path):
                    continue
                if os.path.getsize(path) < min_size:
                    continue
            except OSError:
                continue
            yield path


def find(root: str, min_size: int = 1):
    """Groups of files with identical content, largest waste first."""
    by_size = defaultdict(list)
    for path in walk_files(root, min_size):
        try:
            by_size[os.path.getsize(path)].append(path)
        except OSError:
            continue

    groups = []
    for size, paths in by_size.items():
        if len(paths) < 2:
            continue
        by_hash = defaultdict(list)
        for path in paths:
            try:
                by_hash[sha256_of(path)].append(path)
            except OSError:
                continue
        for digest, same in by_hash.items():
            if len(same) > 1:
                groups.append({"size": size, "sha256": digest, "paths": sorted(same)})

    groups.sort(key=lambda group: group["size"] * (len(group["paths"]) - 1), reverse=True)
    return groups


def wasted_bytes(groups) -> int:
    return sum(group["size"] * (len(group["paths"]) - 1) for group in groups)


def human(num: float) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(num) < 1024 or unit == "TB":
            return "{0:.1f} {1}".format(num, unit) if unit != "B" else "{0:.0f} B".format(num)
        num /= 1024.0
    return "{0:.1f} TB".format(num)


def render(groups, root: str) -> str:
    if not groups:
        return "no duplicates in {0}".format(root)
    lines = [
        "{0} duplicate group(s), {1} wasted in {2}".format(
            len(groups), human(wasted_bytes(groups)), root
        ),
        "",
    ]
    for index, group in enumerate(groups, 1):
        lines.append(
            "{0}. {1} files of {2}  ({3} wasted)".format(
                index, len(group["paths"]), human(group["size"]),
                human(group["size"] * (len(group["paths"]) - 1)),
            )
        )
        for path in group["paths"]:
            lines.append("     " + path)
        lines.append("")
    return "\n".join(lines).rstrip()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="dupfind",
        description="Find duplicate files by size and sha256, and show how much space they waste.",
    )
    parser.add_argument("folder", nargs="?", default=".", help="folder to scan (default: .)")
    parser.add_argument("-m", "--min-size", type=int, default=1, help="ignore files smaller than this many bytes")
    parser.add_argument("--json", action="store_true", help="print JSON")
    parser.add_argument("--version", action="version", version="dupfind 0.1.0")
    args = parser.parse_args(argv)

    if not os.path.isdir(args.folder):
        print("dupfind: {0} is not a folder".format(args.folder), file=sys.stderr)
        return 2

    groups = find(args.folder, args.min_size)
    if args.json:
        import json

        print(json.dumps({"root": args.folder, "groups": groups,
                          "wasted_bytes": wasted_bytes(groups)}, indent=2))
    else:
        print(render(groups, args.folder))
    return 1 if groups else 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
