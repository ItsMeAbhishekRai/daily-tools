"""folderbackup - zip a folder with a timestamp, print its sha256, list or verify archives."""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import os
import pathlib
import re
import shutil
import sys
import zipfile
from dataclasses import dataclass
from datetime import datetime

VERSION = "0.1.0"

DEFAULT_MAX_FILE_SIZE = 100 * 1024 * 1024
DEFAULT_MAX_FILES = 200_000
DEFAULT_VERIFY_BYTES = 8 * 1024 * 1024 * 1024
CHUNK = 1024 * 1024
FIXED_TIME = (1980, 1, 1, 0, 0, 0)
UNSAFE_CHARS = re.compile(r"[^A-Za-z0-9._-]+")
DRIVE_LETTER = re.compile(r"^[A-Za-z]:")


class BackupError(Exception):
    """A problem the user has to fix. The CLI turns this into exit code 2."""


@dataclass(frozen=True)
class Entry:
    """One file that goes into the archive."""

    path: pathlib.Path
    arcname: str
    size: int


def human_bytes(count: int) -> str:
    """A short size a person can read: 812 B, 4.2 KB, 1.3 MB."""
    value = float(count)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024 or unit == "TB":
            return "{0:.0f} {1}".format(value, unit) if unit == "B" else "{0:.1f} {1}".format(value, unit)
        value /= 1024.0
    return "{0:.1f} TB".format(value)


def sanitise(name: str) -> str:
    """A file name that cannot climb out of the folder it is written in."""
    cleaned = UNSAFE_CHARS.sub("-", name).strip("-._")
    return cleaned or "backup"


def check_name(name: str) -> str:
    """Refuse a --name that is a path rather than a plain file name."""
    if "/" in name or "\\" in name or name.strip() in (".", ".."):
        raise BackupError(
            "--name must be a plain file name, not a path: {0!r}".format(name))
    if not name.strip():
        raise BackupError("--name cannot be empty")
    return name


def archive_name(source: str, now=None, name: str = None) -> str:
    """<folder>-<timestamp>.zip by default; exactly <name> when one is given."""
    if name:
        base = check_name(name)
        if base.lower().endswith(".zip"):
            base = base[:-4]
        return sanitise(base) + ".zip"
    stamp = (now or datetime.now()).strftime("%Y%m%d-%H%M%S")
    return "{0}-{1}.zip".format(sanitise(pathlib.Path(source).resolve().name), stamp)


def is_excluded(rel: str, patterns) -> bool:
    """Match a relative path, or just its file name, against the exclude globs."""
    if not patterns:
        return False
    name = rel.rsplit("/", 1)[-1]
    return any(
        fnmatch.fnmatchcase(rel, pattern) or fnmatch.fnmatchcase(name, pattern)
        for pattern in patterns
    )


def inside(root: pathlib.Path, candidate: pathlib.Path) -> bool:
    """True when candidate resolves to something at or below root."""
    try:
        candidate.resolve().relative_to(root)
        return True
    except (ValueError, OSError):
        return False


def collect(source, patterns=(), max_file_size: int = DEFAULT_MAX_FILE_SIZE,
            max_files: int = DEFAULT_MAX_FILES, follow_symlinks: bool = False):
    """Walk source and return (entries, skipped).

    entries - Entry objects sorted by archive name.
    skipped - (relative path, reason) pairs, sorted.

    Directory symlinks are never descended into. File symlinks are skipped unless
    follow_symlinks is set, and a link that resolves outside the folder is skipped
    even then, so an archive can never carry data from outside the folder asked for.
    """
    root = pathlib.Path(source)
    if not root.is_dir():
        raise BackupError("{0} is not a folder".format(root))
    root = root.resolve()

    entries = []
    skipped = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames.sort()
        filenames.sort()
        here = pathlib.Path(dirpath)

        for name in list(dirnames):
            full = here / name
            rel = full.relative_to(root).as_posix()
            if full.is_symlink():
                skipped.append((rel, "symlink to a folder"))
                dirnames.remove(name)
            elif is_excluded(rel, patterns):
                skipped.append((rel, "excluded"))
                dirnames.remove(name)

        for name in filenames:
            full = here / name
            rel = full.relative_to(root).as_posix()
            if is_excluded(rel, patterns):
                skipped.append((rel, "excluded"))
                continue
            if full.is_symlink():
                if not follow_symlinks:
                    skipped.append((rel, "symlink"))
                    continue
                if not inside(root, full):
                    skipped.append((rel, "symlink pointing outside the folder"))
                    continue
            try:
                size = full.stat().st_size
            except OSError:
                skipped.append((rel, "unreadable"))
                continue
            if size > max_file_size:
                skipped.append((rel, "over the size limit"))
                continue
            if len(entries) >= max_files:
                raise BackupError(
                    "more than {0} files; raise --max-files or exclude some".format(max_files))
            entries.append(Entry(full, rel, size))

    entries.sort(key=lambda entry: entry.arcname)
    skipped.sort()
    return entries, skipped


def sha256_file(path, chunk: int = CHUNK) -> str:
    """The sha256 of a file, read in chunks so size does not matter."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(chunk), b""):
            digest.update(block)
    return digest.hexdigest()


def create(target, entries, reproducible: bool = False) -> str:
    """Write the archive and return the sha256 of the finished file.

    Members are streamed in, so a large file costs memory in chunks, not whole.
    """
    target = pathlib.Path(target)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for entry in entries:
            if reproducible:
                info = zipfile.ZipInfo(entry.arcname, date_time=FIXED_TIME)
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o644 << 16
                with open(entry.path, "rb") as handle, archive.open(info, "w") as member:
                    shutil.copyfileobj(handle, member, CHUNK)
            else:
                archive.write(str(entry.path), entry.arcname)
    return sha256_file(target)


def member_is_safe(name: str) -> bool:
    """False for a member name that would land outside the folder it is extracted into."""
    if not name:
        return False
    text = name.replace("\\", "/")
    if text.startswith("/") or DRIVE_LETTER.match(text):
        return False
    return ".." not in text.split("/")


def inspect(archive) -> dict:
    """Read only the archive index: names, sizes, and any name that would escape.

    Nothing is decompressed here, so a hostile archive cannot expand in memory.
    """
    archive = pathlib.Path(archive)
    if not archive.is_file():
        raise BackupError("{0} does not exist".format(archive))
    try:
        with zipfile.ZipFile(archive) as handle:
            infos = handle.infolist()
    except zipfile.BadZipFile as exc:
        raise BackupError("{0} is not a readable zip archive: {1}".format(archive, exc))

    entries = [
        {
            "name": info.filename,
            "size": info.file_size,
            "packed": info.compress_size,
            "date": "{0:04d}-{1:02d}-{2:02d} {3:02d}:{4:02d}".format(*info.date_time[:5]),
            "safe": member_is_safe(info.filename),
        }
        for info in infos
    ]
    return {
        "archive": str(archive),
        "files": len(entries),
        "bytes": sum(entry["size"] for entry in entries),
        "packed": sum(entry["packed"] for entry in entries),
        "unsafe": [entry["name"] for entry in entries if not entry["safe"]],
        "entries": entries,
    }


def verify(archive, limit_bytes: int = DEFAULT_VERIFY_BYTES,
           max_files: int = DEFAULT_MAX_FILES) -> dict:
    """Check every member's CRC.

    verify() decompresses everything, so it refuses an archive whose declared
    contents are bigger than limit_bytes or has more members than max_files.
    """
    archive = pathlib.Path(archive)
    if not archive.is_file():
        raise BackupError("{0} does not exist".format(archive))
    try:
        with zipfile.ZipFile(archive) as handle:
            infos = handle.infolist()
            if len(infos) > max_files:
                raise BackupError(
                    "{0} declares {1} members; refusing to verify more than {2}".format(
                        archive, len(infos), max_files))
            declared = sum(info.file_size for info in infos)
            if declared > limit_bytes:
                raise BackupError(
                    "{0} declares {1}; refusing to verify more than {2}".format(
                        archive, human_bytes(declared), human_bytes(limit_bytes)))
            broken = handle.testzip()
    except zipfile.BadZipFile as exc:
        raise BackupError("{0} is not a readable zip archive: {1}".format(archive, exc))
    return {"archive": str(archive), "files": len(infos), "ok": broken is None, "bad": broken}


def _reasons(skipped) -> str:
    """'excluded 2, symlink 1' - a count per reason, in reason order."""
    counts = {}
    for _path, reason in skipped:
        counts[reason] = counts.get(reason, 0) + 1
    return ", ".join("{0} {1}".format(reason, counts[reason]) for reason in sorted(counts))


def backup(args) -> int:
    """The default mode: collect, write, checksum, verify."""
    source = pathlib.Path(args.source)
    if not source.exists():
        raise BackupError("{0} does not exist".format(source))
    if not source.is_dir():
        raise BackupError("{0} is not a folder".format(source))

    out_dir = pathlib.Path(args.out)
    name = archive_name(args.source, name=args.name)
    target = (out_dir / name).resolve()
    if out_dir.resolve() not in target.parents:
        raise BackupError("refusing to write outside {0}".format(out_dir.resolve()))
    shown = pathlib.Path(args.out) / name

    entries, skipped = collect(
        source,
        patterns=args.exclude,
        max_file_size=args.max_file_size,
        max_files=args.max_files,
        follow_symlinks=args.follow_symlinks,
    )
    total = sum(entry.size for entry in entries)
    inside_source = inside(source.resolve(), target)

    if args.dry_run:
        if args.json:
            print(json.dumps({
                "source": str(source), "target": str(target), "files": len(entries),
                "bytes": total, "entries": [entry.arcname for entry in entries],
                "skipped": [{"path": path, "reason": reason} for path, reason in skipped],
                "dry_run": True,
            }, indent=2))
        else:
            print("folderbackup: dry run, nothing written")
            for entry in entries:
                print("  {0:>10}  {1}".format(human_bytes(entry.size), entry.arcname))
            print("  {0} files, {1} -> {2}".format(len(entries), human_bytes(total), shown))
            if skipped:
                print("  skipped: {0}".format(_reasons(skipped)))
        return 0

    out_dir.mkdir(parents=True, exist_ok=True)
    if target.exists() and not args.force:
        raise BackupError("{0} already exists; pass --force to overwrite it".format(shown))

    digest = create(target, entries, reproducible=args.reproducible)
    checked = verify(target)

    if args.json:
        print(json.dumps({
            "source": str(source), "archive": str(target), "files": len(entries),
            "bytes": total, "sha256": digest, "verified": checked["ok"],
            "skipped": [{"path": path, "reason": reason} for path, reason in skipped],
            "dry_run": False,
        }, indent=2))
    else:
        print("folderbackup: {0} -> {1}".format(source, shown))
        print("  files     {0}".format(len(entries)))
        print("  bytes     {0}".format(human_bytes(total)))
        print("  sha256    {0}".format(digest))
        if skipped:
            print("  skipped   {0} ({1})".format(len(skipped), _reasons(skipped)))
        print("  verified  {0}".format("ok" if checked["ok"] else "FAILED: " + str(checked["bad"])))
        if inside_source:
            print("  note      the archive is inside the folder it backs up; "
                  "the next run will include it")

    if not checked["ok"]:
        print("folderbackup: {0} did not verify".format(target), file=sys.stderr)
        return 1
    return 0


def listing(args) -> int:
    """--list: what is in an archive, and whether any name would escape."""
    report = inspect(args.list_archive)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print("archive   {0}".format(report["archive"]))
        print("files     {0}".format(report["files"]))
        print("bytes     {0}".format(human_bytes(report["bytes"])))
        print("packed    {0}".format(human_bytes(report["packed"])))
        print("")
        print("{0:>10}  {1}".format("SIZE", "NAME"))
        for entry in report["entries"]:
            print("{0:>10}  {1}".format(human_bytes(entry["size"]), entry["name"]))
        if report["unsafe"]:
            print("")
            print("{0} member(s) would escape on extraction: {1}".format(
                len(report["unsafe"]), ", ".join(report["unsafe"])))
    if report["unsafe"]:
        print("folderbackup: {0} has {1} unsafe member name(s)".format(
            report["archive"], len(report["unsafe"])), file=sys.stderr)
        return 1
    return 0


def checking(args) -> int:
    """--verify: decompress every member and check its CRC."""
    report = verify(args.verify_archive, limit_bytes=args.max_bytes)
    if args.json:
        print(json.dumps(report, indent=2))
    elif report["ok"]:
        print("folderbackup: {0} verified, {1} files".format(report["archive"], report["files"]))
    else:
        print("folderbackup: {0} is damaged at {1}".format(report["archive"], report["bad"]),
              file=sys.stderr)
    return 0 if report["ok"] else 1


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="folderbackup",
        description="Zip a folder with a timestamp, print its sha256, list or verify archives.",
    )
    parser.add_argument("source", nargs="?", help="folder to back up")
    parser.add_argument("--out", metavar="DIR", default=".",
                        help="where to write the archive (default: current folder)")
    parser.add_argument("--name", metavar="FILE",
                        help="archive file name (default: <folder>-<timestamp>.zip)")
    parser.add_argument("--exclude", action="append", default=[], metavar="PATTERN",
                        help="skip paths or file names matching this glob; repeatable")
    parser.add_argument("--max-file-size", type=int, default=DEFAULT_MAX_FILE_SIZE,
                        metavar="BYTES", help="skip files larger than this (default: 100 MiB)")
    parser.add_argument("--max-files", type=int, default=DEFAULT_MAX_FILES, metavar="N",
                        help="refuse to archive more than N files (default: 200000)")
    parser.add_argument("--follow-symlinks", action="store_true",
                        help="include file symlinks whose target is inside the folder")
    parser.add_argument("--reproducible", action="store_true",
                        help="fixed member timestamps, so the same tree gives the same sha256")
    parser.add_argument("--dry-run", action="store_true",
                        help="list what would be archived and write nothing")
    parser.add_argument("--force", action="store_true", help="overwrite an existing archive")
    parser.add_argument("--list", dest="list_archive", metavar="ARCHIVE",
                        help="list an archive's contents and flag unsafe names")
    parser.add_argument("--verify", dest="verify_archive", metavar="ARCHIVE",
                        help="check every member's CRC")
    parser.add_argument("--max-bytes", type=int, default=DEFAULT_VERIFY_BYTES, metavar="BYTES",
                        help="refuse to verify an archive declaring more than this (default: 8 GiB)")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--version", action="version", version="folderbackup " + VERSION)
    args = parser.parse_args(argv)

    try:
        if args.max_file_size < 0:
            raise BackupError("--max-file-size cannot be negative")
        if args.max_files < 1:
            raise BackupError("--max-files must be at least 1")
        if args.max_bytes < 1:
            raise BackupError("--max-bytes must be at least 1")
        if args.list_archive:
            return listing(args)
        if args.verify_archive:
            return checking(args)
        if not args.source:
            print("folderbackup: give a folder to back up, or --list/--verify an archive",
                  file=sys.stderr)
            return 2
        return backup(args)
    except BackupError as exc:
        print("folderbackup: {0}".format(exc), file=sys.stderr)
        return 2
    except OSError as exc:
        print("folderbackup: {0}".format(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
