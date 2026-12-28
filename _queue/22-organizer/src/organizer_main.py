"""organizer - sort a messy folder into subfolders by file type, safely.

Dry-run is the default: nothing moves until you pass ``--apply``. Files are
never overwritten, symlinks and special files are skipped, and every folder
name comes from a fixed table or a sanitised extension, never from a raw
filename.
"""
from __future__ import annotations

import argparse
import errno
import json
import os
import re
import sys

# Bounds so a huge or hostile folder cannot exhaust memory or CPU.
MAX_ENTRIES = 50_000
MAX_EXT_CHARS = 12
MAX_NAME_CHARS = 255

CATEGORIES = {
    "Images": {
        "jpg", "jpeg", "png", "gif", "bmp", "webp", "svg", "tif", "tiff",
        "heic", "heif", "raw", "cr2", "nef", "arw",
    },
    "Documents": {
        "pdf", "doc", "docx", "txt", "md", "rst", "rtf", "odt", "xls", "xlsx",
        "ods", "ppt", "pptx", "odp", "csv", "epub",
    },
    "Audio": {
        "mp3", "wav", "flac", "aac", "ogg", "oga", "m4a", "wma", "opus", "mid",
        "midi",
    },
    "Video": {
        "mp4", "mkv", "avi", "mov", "wmv", "webm", "flv", "m4v", "mpg", "mpeg",
        "3gp",
    },
    "Archives": {
        "zip", "rar", "7z", "tar", "gz", "bz2", "xz", "tgz", "tbz2", "txz",
        "zst", "iso", "cab",
    },
    "Code": {
        "py", "js", "ts", "jsx", "tsx", "html", "htm", "css", "scss", "json",
        "xml", "yaml", "yml", "toml", "ini", "cfg", "sh", "bash", "zsh", "sql",
        "c", "h", "cpp", "hpp", "java", "go", "rs", "rb", "php", "pl", "lua",
    },
    "Installers": {
        "exe", "msi", "deb", "rpm", "apk", "dmg", "pkg", "appimage",
    },
    "Fonts": {"ttf", "otf", "woff", "woff2", "eot"},
}

EXT_TO_CATEGORY = {
    ext: category for category, extensions in CATEGORIES.items() for ext in extensions
}
EXT_RE = re.compile(r"^[a-z0-9]{1,%d}$" % MAX_EXT_CHARS)


class OrganizerError(Exception):
    """A folder or argument that cannot be processed safely."""


def extension_of(name: str) -> str:
    """Return the lower-case extension without the dot, or '' if unusable."""
    ext = os.path.splitext(name)[1].lower().lstrip(".")
    if not ext or not EXT_RE.match(ext):
        return ""
    return ext


def folder_for(name: str, by: str = "category") -> str:
    """Return the destination folder name for one file name.

    The result is always a single path component: a fixed category name or a
    sanitised lower-case extension. It can never contain a path separator.
    """
    if by not in ("category", "ext"):
        raise ValueError("by must be 'category' or 'ext'")
    ext = extension_of(name)
    if by == "ext":
        return ext or "other"
    if not ext:
        return "Other"
    return EXT_TO_CATEGORY.get(ext, "Other")


def fit_destination_name(name: str, limit: int = MAX_NAME_CHARS) -> str:
    """Trim a very long file name so it still fits the filesystem limit."""
    if len(name) <= limit:
        return name
    stem, ext = os.path.splitext(name)
    keep = max(1, limit - len(ext))
    return stem[:keep] + ext


def numbered_name(name: str, index: int, limit: int = MAX_NAME_CHARS) -> str:
    """Return ``stem (index).ext``, trimmed to fit the filesystem limit."""
    stem, ext = os.path.splitext(name)
    suffix = " ({0})".format(index)
    keep = max(1, limit - len(ext) - len(suffix))
    return stem[:keep] + suffix + ext


def _destination_folder(root: str, folder: str) -> str:
    """Validate one destination folder and return its path.

    Refuses a symlinked folder, a non-directory with that name, and any path
    that would resolve outside the target folder.
    """
    path = os.path.join(root, folder)
    if os.path.lexists(path):
        if os.path.islink(path):
            raise OrganizerError(
                "refusing to move into a symlinked folder: {0}".format(path))
        if not os.path.isdir(path):
            raise OrganizerError(
                "destination exists and is not a folder: {0}".format(path))
    root_real = os.path.realpath(root)
    dest_real = os.path.realpath(path)
    try:
        common = os.path.commonpath([root_real, dest_real])
    except ValueError:
        raise OrganizerError("destination escapes the target folder: {0}".format(path))
    if common != root_real:
        raise OrganizerError("destination escapes the target folder: {0}".format(path))
    return path


def _scan(root: str, include_hidden: bool):
    """List regular files directly inside root, sorted, with skip counts."""
    entries = []
    hidden = 0
    special = 0
    seen = 0
    try:
        with os.scandir(root) as iterator:
            for entry in iterator:
                seen += 1
                if seen > MAX_ENTRIES:
                    raise OrganizerError(
                        "folder has more than {0} entries; refusing to scan it".format(
                            MAX_ENTRIES))
                name = entry.name
                if not include_hidden and name.startswith("."):
                    hidden += 1
                    continue
                try:
                    if entry.is_symlink() or not entry.is_file(follow_symlinks=False):
                        special += 1
                        continue
                except OSError:
                    special += 1
                    continue
                entries.append(name)
    except OSError as exc:
        raise OrganizerError("cannot read folder {0!r}: {1}".format(root, exc))
    entries.sort()
    return entries, {"hidden": hidden, "special": special}


def plan_moves(root: str, by: str = "category", include_hidden: bool = False):
    """Work out every move without changing anything on disk."""
    if by not in ("category", "ext"):
        raise OrganizerError("--by must be 'category' or 'ext'")
    if not os.path.lexists(root):
        raise OrganizerError("folder does not exist: {0}".format(root))
    if os.path.islink(root):
        raise OrganizerError("refusing to organize a symlinked folder: {0}".format(root))
    if not os.path.isdir(root):
        raise OrganizerError("not a folder: {0}".format(root))

    names, skipped = _scan(root, include_hidden)
    taken = set()
    moves = []
    for name in names:
        folder = folder_for(name, by)
        _destination_folder(root, folder)
        base_name = fit_destination_name(name)
        dest_name = base_name
        index = 1
        while True:
            key = (folder, dest_name)
            if key not in taken and not os.path.lexists(
                    os.path.join(root, folder, dest_name)):
                break
            dest_name = numbered_name(base_name, index)
            index += 1
        taken.add((folder, dest_name))
        moves.append({
            "from": name,
            "folder": folder,
            "name": dest_name,
            "to": folder + "/" + dest_name,
        })
    return moves, skipped


def _move_no_overwrite(src: str, dst: str) -> None:
    """Move src to dst without ever overwriting an existing dst.

    A hard link fails atomically when dst exists; on filesystems that do not
    support links, fall back to an existence check plus rename.
    """
    if os.path.lexists(dst):
        raise FileExistsError("destination exists: {0}".format(dst))
    try:
        os.link(src, dst)
    except OSError as exc:
        fallback = {
            errno.EPERM, errno.EOPNOTSUPP, errno.EXDEV, errno.EMLINK,
            errno.EACCES, errno.ENOSYS,
        }
        if hasattr(errno, "ENOTSUP"):
            fallback.add(errno.ENOTSUP)
        if exc.errno not in fallback:
            raise
        if os.path.lexists(dst):
            raise FileExistsError("destination exists: {0}".format(dst))
        os.rename(src, dst)
        return
    try:
        os.unlink(src)
    except OSError:
        try:
            os.unlink(dst)
        except OSError:
            pass
        raise


def apply_moves(root: str, moves):
    """Perform the planned moves. Returns (moved_count, failed_list)."""
    moved = 0
    failed = []
    for move in moves:
        src = os.path.join(root, move["from"])
        try:
            folder_path = _destination_folder(root, move["folder"])
            os.makedirs(folder_path, exist_ok=True)
            dst = os.path.join(folder_path, move["name"])
            _move_no_overwrite(src, dst)
        except (OSError, OrganizerError) as exc:
            failed.append({
                "from": move["from"],
                "to": move["to"],
                "error": str(exc),
            })
        else:
            moved += 1
    return moved, failed


def render_text(result: dict) -> str:
    """Format a result dict for a terminal."""
    lines = []
    moves = result["moves"]
    failed = result["failed"]
    skipped = result["skipped"]
    if not moves:
        extra = ""
        if skipped["hidden"] or skipped["special"]:
            extra = " (skipped {0} hidden, {1} special)".format(
                skipped["hidden"], skipped["special"])
        lines.append("organizer: no files to organize in {0}{1}".format(
            result["folder"], extra))
        return "\n".join(lines)

    if result["dry_run"]:
        lines.append("organizer: dry run - nothing will be moved (pass --apply to move)")
        for move in moves:
            lines.append("  {0}  <-  {1}".format(move["to"], move["from"]))
        lines.append(
            "{0} file(s) would move into {1} folder(s); skipped {2} hidden, "
            "{3} special.".format(
                len(moves), len(result["folders"]), skipped["hidden"],
                skipped["special"]))
        return "\n".join(lines)

    failed_from = {item["from"] for item in failed}
    for move in moves:
        if move["from"] in failed_from:
            continue
        lines.append("  moved {0} -> {1}".format(move["from"], move["to"]))
    for item in failed:
        lines.append("  failed {0}: {1}".format(item["from"], item["error"]))
    lines.append(
        "{0} of {1} file(s) moved into {2} folder(s), {3} failed; skipped {4} "
        "hidden, {5} special.".format(
            result["moved"], len(moves), len(result["folders"]), len(failed),
            skipped["hidden"], skipped["special"]))
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="organizer",
        description="Sort a messy folder into subfolders by file type. Dry run by default.")
    parser.add_argument(
        "folder", nargs="?", default=".",
        help="folder to organize (default: the current directory)")
    parser.add_argument(
        "--by", choices=("category", "ext"), default="category",
        help="group by file category (default) or by raw extension")
    parser.add_argument(
        "--apply", action="store_true",
        help="actually move the files; without it this is a dry run")
    parser.add_argument(
        "--include-hidden", action="store_true",
        help="also organize dotfiles (skipped by default)")
    parser.add_argument(
        "--json", action="store_true",
        help="print the plan and result as JSON")
    args = parser.parse_args(argv)

    try:
        planned, skipped = plan_moves(args.folder, args.by, args.include_hidden)
    except OrganizerError as exc:
        print("organizer: {0}".format(exc), file=sys.stderr)
        return 2

    dry_run = not args.apply
    if dry_run:
        moved = 0
        failed = []
    else:
        moved, failed = apply_moves(args.folder, planned)

    result = {
        "folder": args.folder,
        "by": args.by,
        "dry_run": dry_run,
        "moves": [{"from": item["from"], "to": item["to"]} for item in planned],
        "failed": failed,
        "skipped": skipped,
        "folders": sorted({item["folder"] for item in planned}),
        "count": len(planned),
        "moved": moved,
    }
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print(render_text(result))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
