"""Publish one queued tool into tools/ and refresh the README table.

Run by .github/workflows/daily-publish.yml once a day. Also usable locally:

    python _scripts/publish.py            # publish the next tool
    python _scripts/publish.py --dry-run  # say what would be published
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import shutil
import sys
from datetime import date

ROOT = pathlib.Path(__file__).resolve().parent.parent
QUEUE = ROOT / "_queue"
TOOLS = ROOT / "tools"
README = ROOT / "README.md"
MARK_START = "<!-- TOOLS:START -->"
MARK_END = "<!-- TOOLS:END -->"


def queued_items():
    """Queue folders that still contain something, in name order."""
    if not QUEUE.is_dir():
        return []
    items = []
    for folder in sorted(QUEUE.iterdir()):
        if folder.is_dir() and any(folder.iterdir()):
            items.append(folder)
    return items


def published_names():
    if not TOOLS.is_dir():
        return set()
    return {folder.name for folder in TOOLS.iterdir() if folder.is_dir()}


def next_item():
    """The first queued folder whose tool name is not published yet."""
    done = published_names()
    for folder in queued_items():
        name = re.sub(r"^\d+[-_]", "", folder.name)
        if name not in done:
            return folder, name
    return None, None


META_KEYS = ("name", "description", "category", "difficulty")


def read_meta(folder: pathlib.Path) -> dict:
    """The candidate's own metadata, which must already be complete.

    DT-20261215-006: the publisher used to invent a missing meta.json and then
    validate its own invention. It now refuses instead.
    """
    meta_path = folder / "meta.json"
    if not meta_path.exists():
        raise SystemExit("_queue/{0} has no meta.json - refusing to publish".format(folder.name))
    try:
        meta = json.loads(meta_path.read_text())
    except ValueError as exc:
        raise SystemExit("_queue/{0}/meta.json is not valid JSON: {1}".format(folder.name, exc))
    missing = [key for key in META_KEYS if not str(meta.get(key, "")).strip()]
    if missing:
        raise SystemExit(
            "_queue/{0}/meta.json is missing: {1}".format(folder.name, ", ".join(missing))
        )
    return meta


def publish(folder: pathlib.Path, name: str, today: str) -> pathlib.Path:
    """Validate, then move atomically.

    DT-20261215-002: validation runs before the move, and the move goes through a
    temporary name so a failure puts the candidate back in the queue instead of
    leaving a half-published tool in tools/.
    """
    TOOLS.mkdir(parents=True, exist_ok=True)
    target = TOOLS / name
    if target.exists():
        raise SystemExit("tools/{0} already exists".format(name))

    check_layout(folder)
    meta = read_meta(folder)

    incoming = TOOLS / ".{0}.incoming".format(name)
    if incoming.exists():
        shutil.rmtree(str(incoming))
    shutil.move(str(folder), str(incoming))
    try:
        meta["name"] = name
        meta["added"] = today
        (incoming / "meta.json").write_text(json.dumps(meta, indent=2) + "\n")
        os.replace(str(incoming), str(target))
    except BaseException:
        if incoming.exists() and not target.exists():
            shutil.move(str(incoming), str(folder))
        raise
    return target


def tool_meta():
    metas = []
    if not TOOLS.is_dir():
        return metas
    for folder in sorted(TOOLS.iterdir()):
        meta_path = folder / "meta.json"
        if folder.is_dir() and meta_path.exists():
            meta = json.loads(meta_path.read_text())
            meta.setdefault("name", folder.name)
            metas.append(meta)
    metas.sort(key=lambda m: (m.get("added", ""), m.get("name", "")))
    return metas


REQUIRED = ("README.md", "LICENSE", "CHANGELOG.md", "CONTRIBUTING.md",
            "SECURITY.md", "requirements.txt", "pyproject.toml", ".gitignore",
            "meta.json", "src/main.py", "tests/test_main.py")


def check_layout(target: pathlib.Path) -> None:
    """A published tool must carry every file the project promises."""
    missing = [name for name in REQUIRED if not (target / name).exists()]
    if missing:
        raise SystemExit(
            "tools/{0} is incomplete, missing: {1}".format(target.name, ", ".join(missing))
        )


def table() -> str:
    lines = [
        "| # | Tool | What it does | Category | Difficulty | Added |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for index, meta in enumerate(tool_meta(), 1):
        lines.append(
            "| {0} | [{1}](tools/{1}) | {2} | {3} | {4} | {5} |".format(
                index,
                meta.get("name", "?"),
                meta.get("description", "").replace("|", "/"),
                meta.get("category", "Developer Tools"),
                meta.get("difficulty", "easy"),
                meta.get("added") or "-",
            )
        )
    if len(lines) == 2:
        lines.append("| - | _coming soon_ | | | |")
    return "\n".join(lines)


def update_readme() -> None:
    text = README.read_text(encoding="utf-8")
    if MARK_START not in text or MARK_END not in text:
        raise SystemExit("README.md is missing the TOOLS markers")
    block = MARK_START + "\n" + table() + "\n" + MARK_END
    new = re.sub(
        re.escape(MARK_START) + r".*?" + re.escape(MARK_END), lambda _: block, text, flags=re.S
    )
    README.write_text(new, encoding="utf-8")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Publish the next queued tool.")
    parser.add_argument("--dry-run", action="store_true", help="only print what would happen")
    parser.add_argument("--date", default=date.today().isoformat(), help="date to stamp")
    args = parser.parse_args(argv)

    folder, name = next_item()
    if folder is None:
        print("queue is empty - nothing to publish")
        return 0

    if args.dry_run:
        print("would publish {0} as tools/{1}".format(folder.name, name))
        return 0

    publish(folder, name, args.date)
    update_readme()
    print("published tools/{0}".format(name))
    return 0


if __name__ == "__main__":
    sys.exit(main())
