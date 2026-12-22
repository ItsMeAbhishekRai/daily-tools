"""folderbackup - a timestamped zip of a folder, with a sha256 manifest and a verify step.

Three verbs, one idea: you should be able to prove that the copy you made is the
copy you meant to make.

    python src/main.py backup ~/notes
    python src/main.py verify backup-notes-20261222-093000.zip
    python src/main.py list backup-notes-20261222-093000.zip

Every file's sha256 is written into the archive itself as
``_backup_manifest.sha256`` in ``sha256sum`` format, so the archive can be
checked by this tool, by ``hashcheck``, or by ``sha256sum -c`` after extraction.
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import os
import pathlib
import stat
import sys
import time
import zipfile

CHUNK = 1024 * 1024
MANIFEST_NAME = "_backup_manifest.sha256"
DEFAULT_MAX_FILES = 100_000
DEFAULT_MAX_MB = 2048
MAX_MAX_MB = 1024 * 1024
ZIP_EPOCH = (1980, 1, 1, 0, 0, 0)
SPECIAL_BITS = stat.S_IFMT(stat.S_IFREG) | stat.S_IFMT(stat.S_IFDIR)


class BackupError(Exception):
    """Anything the caller did wrong or the filesystem refused."""


def human_bytes(count: int) -> str:
    """A size a person can read, in the units people actually use."""
    size = float(count)
    if size < 1024:
        return "{0} B".format(int(size))
    for unit in ("KB", "MB", "GB", "TB"):
        size /= 1024.0
        if size < 1024 or unit == "TB":
            return "{0:.1f} {1}".format(size, unit)
    return "{0:.1f} TB".format(size)


def sha256_file(path, chunk: int = CHUNK) -> str:
    """The sha256 of a file, read in bounded chunks so a big file cannot exhaust memory."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            block = handle.read(chunk)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def safe_arcname(rel) -> str:
    """A zip member name for a relative path, refusing anything that could escape it.

    DT-20261222-001: a member name is an instruction to whoever extracts the
    archive. ``../``, a leading slash and a Windows drive letter all mean "write
    outside the folder you picked", so all three are refused here rather than
    discovered later.
    """
    text = str(rel).replace("\\", "/")
    if text.startswith("/"):
        raise BackupError("refusing absolute path: {0}".format(rel))
    parts = []
    for part in text.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            raise BackupError("refusing path that escapes the folder: {0}".format(rel))
        parts.append(part)
    if not parts:
        raise BackupError("refusing empty path")
    name = "/".join(parts)
    head = parts[0]
    if len(head) == 2 and head[1] == ":":
        raise BackupError("refusing drive-letter path: {0}".format(rel))
    if "\x00" in name:
        raise BackupError("refusing NUL byte in path")
    return name


def unsafe_member(name) -> str:
    """Why extracting this member name would be unsafe, or None when it is fine."""
    if not name:
        return "empty name"
    if "\x00" in name:
        return "NUL byte in name"
    normalised = str(name).replace("\\", "/")
    if normalised.startswith("/"):
        return "absolute path"
    parts = normalised.split("/")
    if ".." in parts:
        return "parent-directory escape"
    head = parts[0]
    if len(head) == 2 and head[1] == ":":
        return "drive-letter path"
    return None


def matches_any(rel_posix: str, patterns) -> bool:
    """Does a relative path match any exclude pattern?

    A pattern matches the whole relative path, the file name alone, or a folder
    prefix - so ``node_modules`` drops the whole subtree, not just the folder.
    """
    for pattern in patterns:
        if not pattern:
            continue
        if fnmatch.fnmatch(rel_posix, pattern):
            return True
        if fnmatch.fnmatch(os.path.basename(rel_posix), pattern):
            return True
        if rel_posix.startswith(pattern.rstrip("/") + "/"):
            return True
    return False


def collect_files(src, excludes=(), max_files: int = DEFAULT_MAX_FILES):
    """Every regular file under src, in a stable order.

    Symlinks are never followed and never stored: they can point outside the
    folder, and a loop makes the walk endless. Specials (FIFOs, sockets, devices)
    are skipped too - opening a FIFO blocks forever, which would hang the tool.

    Returns ``(files, skipped, errors)`` where files are
    ``(relative_posix_path, absolute_path, size, mode)`` tuples.
    """
    files = []
    skipped = {"symlink": [], "special": [], "excluded": []}
    errors = []

    def on_error(exc):
        errors.append(str(exc))

    for root, dirs, names in os.walk(str(src), followlinks=False, onerror=on_error):
        dirs.sort()
        names.sort()
        rel_root = os.path.relpath(root, str(src))
        keep = []
        for name in dirs:
            rel = name if rel_root == "." else rel_root + "/" + name
            rel = rel.replace(os.sep, "/")
            full = os.path.join(root, name)
            if matches_any(rel, excludes):
                skipped["excluded"].append(rel + "/")
                continue
            if os.path.islink(full):
                skipped["symlink"].append(rel + "/")
                continue
            keep.append(name)
        dirs[:] = keep

        for name in names:
            full = os.path.join(root, name)
            rel = name if rel_root == "." else rel_root + "/" + name
            rel = rel.replace(os.sep, "/")
            if matches_any(rel, excludes):
                skipped["excluded"].append(rel)
                continue
            try:
                info = os.lstat(full)
            except OSError as exc:
                errors.append("{0}: {1}".format(rel, exc))
                continue
            if stat.S_ISLNK(info.st_mode):
                skipped["symlink"].append(rel)
                continue
            if not stat.S_ISREG(info.st_mode):
                skipped["special"].append(rel)
                continue
            if len(files) >= max_files:
                raise BackupError(
                    "more than {0} files under {1} - raise --max-files or narrow the "
                    "folder".format(max_files, src))
            files.append((rel, full, info.st_size, stat.S_IMODE(info.st_mode)))
    # One stable order for the whole tree, so two runs over unchanged files
    # produce the same listing and the manifest reads like sha256sum output.
    files.sort(key=lambda item: item[0])
    return files, skipped, errors


def _zip_time(mtime: float):
    """A zip timestamp for an mtime, clamped to the range the format can hold."""
    stamp = time.localtime(mtime)[:6]
    return stamp if stamp[0] >= 1980 else ZIP_EPOCH


def create_backup(src, out, excludes=(), max_bytes: int = DEFAULT_MAX_MB * 1024 * 1024,
                  max_files: int = DEFAULT_MAX_FILES, force: bool = False,
                  dry_run: bool = False):
    """Write every regular file under src into a zip at out, with a sha256 manifest.

    Returns a report dict. Raises BackupError for anything the caller can fix.
    """
    src_path = pathlib.Path(src)
    if not src_path.is_dir():
        raise BackupError("not a folder: {0}".format(src))
    out_path = pathlib.Path(out)
    if out_path.exists() and out_path.is_dir():
        raise BackupError("--output is a folder, not a file: {0}".format(out))
    if out_path.exists() and not force:
        raise BackupError("{0} already exists - pass --force to replace it".format(out))
    if not out_path.parent.is_dir():
        raise BackupError("no such folder for --output: {0}".format(out_path.parent))

    files, skipped, errors = collect_files(src_path, excludes, max_files)
    out_real = os.path.realpath(str(out_path))
    files = [item for item in files if os.path.realpath(item[1]) != out_real]
    total = sum(size for _, _, size, _ in files)
    if total > max_bytes:
        raise BackupError(
            "the folder holds {0}, over the {1} limit - raise --max-mb or exclude "
            "more".format(human_bytes(total), human_bytes(max_bytes)))

    report = {
        "source": str(src_path),
        "archive": str(out_path),
        "files": len(files),
        "bytes_in": total,
        "skipped": skipped,
        "errors": list(errors),
        "sha256": None,
        "bytes_out": None,
        "manifest_entries": 0,
        "dry_run": bool(dry_run),
    }
    if dry_run:
        report["bytes_out"] = 0
        report["plan"] = [rel for rel, _, _, _ in files]
        return report

    part = out_path.with_name(out_path.name + ".part")
    if part.exists():
        part.unlink()
    manifest = {}
    try:
        with zipfile.ZipFile(str(part), "w", zipfile.ZIP_DEFLATED) as archive:
            for rel, full, _size, mode in files:
                arcname = safe_arcname(rel)
                info = zipfile.ZipInfo(arcname, date_time=_zip_time(os.path.getmtime(full)))
                info.external_attr = (mode & 0xFFFF) << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                digest = hashlib.sha256()
                try:
                    with open(full, "rb") as source, archive.open(info, "w") as dest:
                        while True:
                            block = source.read(CHUNK)
                            if not block:
                                break
                            digest.update(block)
                            dest.write(block)
                except OSError as exc:
                    errors.append("{0}: {1}".format(rel, exc))
                    continue
                manifest[arcname] = digest.hexdigest()

            lines = ["{0}  {1}".format(manifest[name], name) for name in sorted(manifest)]
            entry = zipfile.ZipInfo(MANIFEST_NAME, date_time=ZIP_EPOCH)
            entry.external_attr = (0o644 & 0xFFFF) << 16
            entry.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(entry, "\n".join(lines) + ("\n" if lines else ""))
        os.replace(str(part), str(out_path))
    except BaseException:
        if part.exists():
            part.unlink()
        raise

    report["sha256"] = sha256_file(out_path)
    report["bytes_out"] = out_path.stat().st_size
    report["manifest_entries"] = len(manifest)
    return report


def read_manifest(archive) -> dict:
    """The path -> sha256 map stored inside a backup, or {} when it carries none."""
    try:
        raw = archive.read(MANIFEST_NAME)
    except KeyError:
        return {}
    entries = {}
    for line in raw.decode("utf-8", "replace").splitlines():
        if not line.strip():
            continue
        parts = line.split("  ", 1)
        if len(parts) != 2 or len(parts[0]) != 64:
            continue
        entries[parts[1].strip()] = parts[0].strip().lower()
    return entries


def verify_archive(path):
    """Re-hash every member of a backup and compare it with the stored manifest."""
    path = pathlib.Path(path)
    result = {
        "archive": str(path),
        "ok": True,
        "entries": 0,
        "checked": 0,
        "missing": [],
        "mismatched": [],
        "extra": [],
        "unsafe": [],
        "errors": [],
        "has_manifest": False,
    }
    if not path.is_file():
        raise BackupError("no such archive: {0}".format(path))
    try:
        archive = zipfile.ZipFile(str(path))
    except zipfile.BadZipFile as exc:
        raise BackupError("not a zip file: {0} ({1})".format(path, exc))

    with archive:
        names = archive.namelist()
        result["entries"] = len(names)
        for name in names:
            problem = unsafe_member(name)
            if problem:
                result["unsafe"].append({"name": name, "problem": problem})
                result["ok"] = False

        manifest = read_manifest(archive)
        result["has_manifest"] = bool(manifest)
        if not manifest:
            result["ok"] = False
            result["errors"].append(
                "no {0} inside this archive - its contents cannot be verified".format(
                    MANIFEST_NAME))
            return result

        stored = set()
        for name in names:
            if name == MANIFEST_NAME or name.endswith("/"):
                continue
            stored.add(name)

        for name in sorted(manifest):
            if name not in stored:
                result["missing"].append(name)
                result["ok"] = False
                continue
            digest = hashlib.sha256()
            try:
                with archive.open(name) as handle:
                    while True:
                        block = handle.read(CHUNK)
                        if not block:
                            break
                        digest.update(block)
            except (zipfile.BadZipFile, OSError) as exc:
                result["errors"].append("{0}: {1}".format(name, exc))
                result["ok"] = False
                continue
            result["checked"] += 1
            if digest.hexdigest() != manifest[name]:
                result["mismatched"].append(name)
                result["ok"] = False

        for name in sorted(stored - set(manifest)):
            result["extra"].append(name)
            result["ok"] = False
    return result


def list_archive(path):
    """Every stored member with its size and the date it was archived."""
    path = pathlib.Path(path)
    if not path.is_file():
        raise BackupError("no such archive: {0}".format(path))
    try:
        archive = zipfile.ZipFile(str(path))
    except zipfile.BadZipFile as exc:
        raise BackupError("not a zip file: {0} ({1})".format(path, exc))
    rows = []
    with archive:
        for info in archive.infolist():
            if info.filename == MANIFEST_NAME:
                continue
            stamp = "%04d-%02d-%02d %02d:%02d" % info.date_time[:5]
            rows.append({
                "name": info.filename,
                "size": info.file_size,
                "packed": info.compress_size,
                "date": stamp,
            })
    return rows


def default_output(src) -> str:
    """backup-<folder>-<YYYYmmdd-HHMMSS>.zip, next to where the tool was run."""
    name = os.path.basename(os.path.abspath(str(src))) or "folder"
    clean = "".join(ch if (ch.isalnum() or ch in "-_") else "-" for ch in name).strip("-")
    stamp = time.strftime("%Y%m%d-%H%M%S", time.localtime())
    return "backup-{0}-{1}.zip".format(clean or "folder", stamp)


def compression_note(bytes_in: int, bytes_out: int) -> str:
    """How the archive size compares with the folder, in plain words."""
    if bytes_in <= 0:
        return "nothing to compress"
    change = int(round(abs(bytes_out - bytes_in) * 100.0 / bytes_in))
    if bytes_out == bytes_in:
        return "same size"
    return "{0}% {1}".format(change, "smaller" if bytes_out < bytes_in else "larger")


def render_backup(report) -> str:
    """The summary printed after a backup, or after a dry run."""
    lines = []
    if report["dry_run"]:
        lines.append("folderbackup: would archive {0} into {1}".format(
            report["source"], report["archive"]))
        for name in report["plan"][:20]:
            lines.append("  + {0}".format(name))
        if len(report["plan"]) > 20:
            lines.append("  ... and {0} more".format(len(report["plan"]) - 20))
    else:
        lines.append("folderbackup: wrote {0}".format(report["archive"]))
    skipped = report["skipped"]
    lines.append("  files        {0}".format(report["files"]))
    lines.append("  size         {0}{1}".format(
        human_bytes(report["bytes_in"]),
        "" if report["dry_run"] else " -> {0} ({1})".format(
            human_bytes(report["bytes_out"]),
            compression_note(report["bytes_in"], report["bytes_out"]),
        ),
    ))
    lines.append("  skipped      {0} symlink(s), {1} special, {2} excluded".format(
        len(skipped["symlink"]), len(skipped["special"]), len(skipped["excluded"])))
    if not report["dry_run"]:
        lines.append("  sha256       {0}".format(report["sha256"]))
        lines.append("  manifest     {0} entries inside the archive".format(
            report["manifest_entries"]))
    for name in skipped["symlink"][:5]:
        lines.append("  not followed {0}".format(name))
    if len(skipped["symlink"]) > 5:
        lines.append("  ... and {0} more symlink(s)".format(len(skipped["symlink"]) - 5))
    for problem in report["errors"][:10]:
        lines.append("  unreadable   {0}".format(problem))
    if len(report["errors"]) > 10:
        lines.append("  ... and {0} more unreadable file(s)".format(len(report["errors"]) - 10))
    if report["errors"] and not report["dry_run"]:
        lines.append("  result       INCOMPLETE - {0} file(s) could not be read".format(
            len(report["errors"])))
    elif not report["dry_run"]:
        lines.append("  result       complete")
    return "\n".join(lines)


def render_verify(result) -> str:
    """The summary printed after a verify, with one line per problem."""
    lines = ["folderbackup: verify {0}".format(result["archive"])]
    lines.append("  entries      {0}".format(result["entries"]))
    lines.append("  hashes       {0} matched, {1} missing, {2} mismatched, {3} unlisted".format(
        result["checked"], len(result["missing"]), len(result["mismatched"]),
        len(result["extra"])))
    for name in result["unsafe"]:
        lines.append("  UNSAFE       {0} ({1})".format(name["name"], name["problem"]))
    for name in result["missing"]:
        lines.append("  MISSING      {0}".format(name))
    for name in result["mismatched"]:
        lines.append("  MISMATCH     {0}".format(name))
    for name in result["extra"]:
        lines.append("  UNLISTED     {0}".format(name))
    for message in result["errors"]:
        lines.append("  ERROR        {0}".format(message))
    lines.append("  result       {0}".format(
        "OK - every file matches its recorded sha256" if result["ok"] else "FAILED"))
    return "\n".join(lines)


def render_list(rows, archive) -> str:
    """The archive contents, largest last, in the order they were stored."""
    total = sum(row["size"] for row in rows)
    lines = ["folderbackup: {0} ({1} files, {2})".format(
        archive, len(rows), human_bytes(total))]
    for row in rows:
        lines.append("  {0}  {1:>9}  {2}".format(row["date"], human_bytes(row["size"]), row["name"]))
    if not rows:
        lines.append("  (empty archive)")
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="folderbackup",
        description="Back up a folder to a timestamped zip, then prove the copy is intact.",
    )
    parser.add_argument("--version", action="version", version="folderbackup 0.1.0")
    subs = parser.add_subparsers(dest="command")

    backup = subs.add_parser("backup", help="archive a folder")
    backup.add_argument("source", help="the folder to archive")
    backup.add_argument("-o", "--output", help="the zip to write (default: backup-<name>-<time>.zip)")
    backup.add_argument("--exclude", action="append", default=[], metavar="GLOB",
                        help="skip a path, file name or folder prefix (repeatable)")
    backup.add_argument("--max-mb", type=int, default=DEFAULT_MAX_MB,
                        help="refuse folders larger than this many MB (default: 2048)")
    backup.add_argument("--max-files", type=int, default=DEFAULT_MAX_FILES,
                        help="refuse folders with more files than this (default: 100000)")
    backup.add_argument("--force", action="store_true", help="replace an existing archive")
    backup.add_argument("--dry-run", action="store_true", help="list what would be archived")

    verify = subs.add_parser("verify", help="re-hash an archive against its manifest")
    verify.add_argument("archive", help="the zip to check")

    listing = subs.add_parser("list", help="show what an archive holds")
    listing.add_argument("archive", help="the zip to read")

    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return 2

    try:
        if args.command == "backup":
            if args.max_mb < 1 or args.max_mb > MAX_MAX_MB:
                print("folderbackup: --max-mb must be between 1 and {0}".format(MAX_MAX_MB),
                      file=sys.stderr)
                return 2
            if args.max_files < 1:
                print("folderbackup: --max-files must be at least 1", file=sys.stderr)
                return 2
            output = args.output or default_output(args.source)
            report = create_backup(
                args.source, output, excludes=args.exclude,
                max_bytes=args.max_mb * 1024 * 1024, max_files=args.max_files,
                force=args.force, dry_run=args.dry_run,
            )
            print(render_backup(report))
            return 1 if report["errors"] else 0

        if args.command == "verify":
            result = verify_archive(args.archive)
            print(render_verify(result))
            return 0 if result["ok"] else 1

        rows = list_archive(args.archive)
        print(render_list(rows, args.archive))
        return 0
    except BackupError as exc:
        print("folderbackup: {0}".format(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
