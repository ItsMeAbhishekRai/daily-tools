"""hashcheck - create and verify sha256 checksum manifests.

The manifest format is the one ``sha256sum`` writes:

    9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08  file.txt
"""
from __future__ import annotations

import argparse
import hashlib
import os
import sys

CHUNK = 1 << 20


def sha256_of(path: str, chunk: int = CHUNK) -> str:
    """The hex sha256 of a file, read in chunks so big files stay cheap."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            block = handle.read(chunk)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def parse_manifest(text: str):
    """Yield (digest, filename) pairs, ignoring blank lines and comments."""
    entries = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(None, 1)
        if len(parts) != 2:
            continue
        digest, name = parts[0].lower(), parts[1].strip()
        if name.startswith("*"):  # binary mode marker from sha256sum
            name = name[1:]
        if len(digest) != 64:
            continue
        entries.append((digest, name))
    return entries


def verify(entries, base: str = "."):
    """Check each entry. Returns (results, failures) where results are dicts."""
    results = []
    failures = 0
    for digest, name in entries:
        path = os.path.join(base, name)
        if not os.path.isfile(path):
            results.append({"file": name, "status": "missing"})
            failures += 1
            continue
        try:
            actual = sha256_of(path)
        except OSError:
            results.append({"file": name, "status": "unreadable"})
            failures += 1
            continue
        if actual == digest:
            results.append({"file": name, "status": "ok"})
        else:
            results.append({"file": name, "status": "mismatch", "expected": digest, "actual": actual})
            failures += 1
    return results, failures


def build_manifest(paths, base: str = ".") -> str:
    """A manifest text for the given files, sorted for stable diffs."""
    lines = []
    for name in sorted(paths):
        lines.append("{0}  {1}".format(sha256_of(os.path.join(base, name)), name))
    return "\n".join(lines) + ("\n" if lines else "")


def render(results) -> str:
    marks = {"ok": "OK  ", "missing": "MISS", "unreadable": "ERR ", "mismatch": "FAIL"}
    lines = []
    for item in results:
        lines.append("{0}  {1}".format(marks.get(item["status"], "?"), item["file"]))
        if item["status"] == "mismatch":
            lines.append("      expected {0}".format(item["expected"]))
            lines.append("      actual   {0}".format(item["actual"]))
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="hashcheck",
        description="Create or verify sha256 checksum manifests.",
    )
    parser.add_argument("files", nargs="*", help="files to hash when using --create")
    parser.add_argument("-c", "--create", action="store_true", help="write a manifest to stdout")
    parser.add_argument("-f", "--file", help="manifest to verify (default: stdin)")
    parser.add_argument("-d", "--dir", default=".", help="base folder for the manifest paths")
    parser.add_argument("-q", "--quiet", action="store_true", help="only print problems")
    parser.add_argument("--version", action="version", version="hashcheck 0.1.0")
    args = parser.parse_args(argv)

    if args.create:
        if not args.files:
            print("hashcheck: --create needs at least one file", file=sys.stderr)
            return 2
        sys.stdout.write(build_manifest(args.files, args.dir))
        return 0

    if args.file:
        try:
            with open(args.file, "r", encoding="utf-8") as handle:
                text = handle.read()
        except OSError as exc:
            print("hashcheck: {0}".format(exc), file=sys.stderr)
            return 2
    else:
        text = sys.stdin.read()

    entries = parse_manifest(text)
    if not entries:
        print("hashcheck: no checksums found", file=sys.stderr)
        return 2

    results, failures = verify(entries, args.dir)
    shown = [item for item in results if not (args.quiet and item["status"] == "ok")]
    if shown:
        print(render(shown))
    print("{0} checked, {1} failed".format(len(results), failures))
    return 1 if failures else 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
