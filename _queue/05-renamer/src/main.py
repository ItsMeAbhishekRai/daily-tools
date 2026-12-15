"""Compatibility shim.

The real module is ``renamer_main``, which is what gets installed and what gives
this tool a unique import name (DT-20261215-054). ``python src/main.py`` and
``python -m main`` keep working exactly as before.
"""
from __future__ import annotations

import sys

from renamer_main import *  # noqa: F401,F403
from renamer_main import main  # noqa: F401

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
        # DT-20261215-031: a pattern must not move files out of the folder.
        if os.path.isabs(target) or os.path.basename(target) != target or target in (".", ".."):
            raise ValueError(
                "bad pattern: {0!r} would place files outside {1}".format(target, directory))
        # DT-20261215-032: an unbounded format spec produced 150 MB of plan text.
        if len(target.encode("utf-8")) > 255:
            raise ValueError("bad pattern: the new name would exceed 255 bytes")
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
    """Rename in two phases, and put every name back if any step fails.

    DT-20261215-033: an OSError used to escape as a traceback and leave the files
    that had already been staged hidden under .renamer-* names.
    """
    staged = []
    done = []
    try:
        for old, new in pairs:
            temporary = os.path.join(directory, ".renamer-{0}".format(old))
            os.rename(os.path.join(directory, old), temporary)
            staged.append((old, temporary, os.path.join(directory, new)))
        for old, temporary, final in staged:
            os.rename(temporary, final)
            done.append((old, final))
    except OSError as exc:
        for old, temporary, final in staged:
            current = final if (old, final) in done else temporary
            original = os.path.join(directory, old)
            if os.path.exists(current) and not os.path.exists(original):
                try:
                    os.rename(current, original)
                except OSError:
                    pass
        raise ValueError("could not rename: {0}".format(exc))
    return staged


def undo_manifest(pairs, directory: str) -> str:
    """A JSON file that --undo can feed back in to reverse the renames."""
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


def undo(manifest_path: str) -> int:
    """Reverse the renames in a manifest written by --undo-file."""
    try:
        with open(manifest_path, "r", encoding="utf-8") as handle:
            manifest = json.load(handle)
    except (OSError, ValueError) as exc:
        print("renamer: cannot read {0}: {1}".format(manifest_path, exc), file=sys.stderr)
        return 2
    directory = manifest.get("directory", "")
    pairs = [(item["from"], item["to"]) for item in manifest.get("renames", [])]
    if not os.path.isdir(directory) or not pairs:
        print("renamer: the manifest names no usable folder or renames", file=sys.stderr)
        return 2
    try:
        apply(directory, pairs)
    except ValueError as exc:
        print("renamer: {0}".format(exc), file=sys.stderr)
        return 1
    print("reversed {0} rename(s) in {1}".format(len(pairs), directory))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="renamer",
        description="Bulk rename files with a pattern. Dry-run unless you pass --apply.",
    )
    parser.add_argument("directory", nargs="?", help="folder whose files should be renamed")
    parser.add_argument(
        "--undo", metavar="FILE",
        help="reverse the renames recorded in an undo manifest")
    parser.add_argument(
        "-p",
        "--pattern",
        help="new name pattern, e.g. 'photo_{n:03d}' - fields: {n} {stem} {ext} {name}",
    )
    parser.add_argument("-e", "--ext", help="only touch files with this extension")
    parser.add_argument("-s", "--start", type=int, default=1, help="first {n} value (default: 1)")
    parser.add_argument("--apply", action="store_true", help="actually rename (default: dry run)")
    parser.add_argument("--undo-file", help="write an undo manifest to this path")
    parser.add_argument("--version", action="version", version="renamer 0.1.0")
    args = parser.parse_args(argv)

    if args.undo:
        return undo(args.undo)

    if not args.directory or not args.pattern:
        print("renamer: give a folder and a pattern, or use --undo", file=sys.stderr)
        return 2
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

    try:
        apply(args.directory, pairs)
    except ValueError as exc:
        print("renamer: {0}".format(exc), file=sys.stderr)
        return 1
    if args.undo_file:
        with open(args.undo_file, "w", encoding="utf-8") as handle:
            handle.write(undo_manifest(pairs, args.directory))
        print("undo manifest written to {0}".format(args.undo_file))
    print("renamed {0} file(s)".format(len(pairs)))
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
