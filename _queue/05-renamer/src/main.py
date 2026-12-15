"""renamer - bulk rename files with a pattern, safely.

Dry-run is the default. Nothing on disk changes until you pass --apply, and even
then a rename that would overwrite an existing file is refused.
"""
from __future__ import annotations

import argparse
import json
import os
import sys


def new_name(pattern: str, index: int, stem: str, ext: str) -> str:
    """Format the pattern. Supported fields: {n}, {stem}, {ext}, {name}."""
    try:
        base = pattern.format(n=index, stem=stem, ext=ext, name=stem + ext)
    except (KeyError, IndexError, ValueError) as exc:
        raise ValueError("bad pattern: {0}".format(exc))
    return base


def plan(directory: str, pattern: str, only_ext: str = None, start: int = 1):
    """Work out every rename without touching the disk."""
    if only_ext and not only_ext.startswith("."):
        only_ext = "." + only_ext
    try:
        names = sorted(os.listdir(directory))
    except OSError as exc:
        raise ValueError(str(exc))

    pairs = []
    index = start
    for name in names:
        full = os.path.join(directory, name)
        if not os.path.isfile(full) or os.path.islink(full):
            continue
        stem, ext = os.path.splitext(name)
        if only_ext and ext.lower() != only_ext.lower():
            continue
        target = new_name(pattern, index, stem, ext)
        if ext and not os.path.splitext(target)[1]:
            target += ext  # a pattern without {ext} keeps the original extension
        if target == name:
            continue
        pairs.append((name, target))
        index += 1
    return pairs


def problems(directory: str, pairs):
    """Reasons this plan cannot be applied: collisions with real files or repeats."""
    issues = []
    targets = {}
    for old, new in pairs:
        if os.path.exists(os.path.join(directory, new)):
            existing = {old for old, _new in pairs}
            if new not in existing:
                issues.append("target already exists: {0}".format(new))
        if new in targets:
            issues.append("two files would become {0}".format(new))
        targets[new] = old
    return issues


def apply(directory: str, pairs):
    """Rename in two phases so swapped names cannot clobber each other."""
    staged = []
    for old, new in pairs:
        temporary = os.path.join(directory, ".renamer-{0}".format(old))
        os.rename(os.path.join(directory, old), temporary)
        staged.append((temporary, os.path.join(directory, new)))
    for temporary, final in staged:
        os.rename(temporary, final)
    return staged


def undo_manifest(pairs, directory: str) -> str:
    """A JSON file you can feed back in to reverse the renames."""
    return json.dumps(
        {"directory": os.path.abspath(directory), "renames": [{"from": n, "to": o} for o, n in pairs]},
        indent=2,
    ) + "\n"


def render(directory: str, pairs, issues) -> str:
    if not pairs:
        return "nothing to rename in {0}".format(directory)
    width = max(len(old) for old, _new in pairs)
    lines = ["{0} file(s) in {1}".format(len(pairs), directory), ""]
    for old, new in pairs:
        lines.append("  {0:<{1}}  ->  {2}".format(old, width, new))
    if issues:
        lines.append("")
        lines.append("CANNOT APPLY:")
        for issue in issues:
            lines.append("  - {0}".format(issue))
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="renamer",
        description="Bulk rename files with a pattern. Dry-run unless you pass --apply.",
    )
    parser.add_argument("directory", help="folder whose files should be renamed")
    parser.add_argument(
        "-p",
        "--pattern",
        required=True,
        help="new name pattern, e.g. 'photo_{n:03d}' - fields: {n} {stem} {ext} {name}",
    )
    parser.add_argument("-e", "--ext", help="only touch files with this extension")
    parser.add_argument("-s", "--start", type=int, default=1, help="first {n} value (default: 1)")
    parser.add_argument("--apply", action="store_true", help="actually rename (default: dry run)")
    parser.add_argument("--undo-file", help="write an undo manifest to this path")
    parser.add_argument("--version", action="version", version="renamer 0.1.0")
    args = parser.parse_args(argv)

    if not os.path.isdir(args.directory):
        print("renamer: {0} is not a folder".format(args.directory), file=sys.stderr)
        return 2

    try:
        pairs = plan(args.directory, args.pattern, args.ext, args.start)
    except ValueError as exc:
        print("renamer: {0}".format(exc), file=sys.stderr)
        return 2

    issues = problems(args.directory, pairs)
    print(render(args.directory, pairs, issues))

    if not args.apply:
        if pairs:
            print("\nthis was a dry run - add --apply to do it")
        return 0
    if issues:
        print("\nrenamer: refusing to apply, fix the problems above", file=sys.stderr)
        return 1

    apply(args.directory, pairs)
    if args.undo_file:
        with open(args.undo_file, "w", encoding="utf-8") as handle:
            handle.write(undo_manifest(pairs, args.directory))
        print("undo manifest written to {0}".format(args.undo_file))
    print("renamed {0} file(s)".format(len(pairs)))
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
