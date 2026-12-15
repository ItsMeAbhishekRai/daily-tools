"""Render a terminal-style demo GIF and PNG for a tool in this repo.

The animation shows the tool's real output: the commands in a tool's ``meta.json``
are executed, their output is captured, and each line is then revealed in a
terminal frame. Nothing in the picture is invented - if the tool fails, the GIF
shows the failure.

Usage:

    python _scripts/demo.py tools/linuxhealth
    python _scripts/demo.py _queue/01-dirstat --width 960

A tool's meta.json supplies the demo:

    "demo_setup": "mkdir -p photos && ...",     optional shell snippet, runs first
    "demo": ["python -m dirstat.cli photos --top 4"]

Output goes to ``<tool>/screenshots/demo.gif`` and ``<tool>/screenshots/preview.png``.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

BG = (16, 19, 26)
BAR = (27, 32, 48)
TEXT = (214, 222, 235)
PROMPT = (126, 231, 135)
DIM = (107, 122, 144)
DOTS = [(255, 95, 86), (255, 189, 46), (39, 201, 63)]

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
]


def load_font(size: int):
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def wrap(text: str, width: int):
    """Break a long line into terminal-width pieces."""
    pieces = []
    for line in text.splitlines() or [""]:
        line = line.replace("\t", "    ").rstrip()
        while len(line) > width:
            pieces.append(line[:width])
            line = line[width:]
        pieces.append(line)
    return pieces


# DT-20261215-001: nothing from meta.json is ever handed to a shell.
# A demo entry is an argv array and the program must be on this list.
ALLOWED_BINARIES = {
    "python", "python3", "ls", "cat", "find", "wc", "head", "tail",
    "echo", "printf", "sha256sum", "openssl", "sort",
}
FIXTURE_OPS = {"mkdir", "write", "append", "random", "touch", "copy", "run"}
EXIT_MARKER = "@exit"


def _check_argv(entry, where: str):
    """Validate one argv array. Raises SystemExit with an actionable message."""
    if not isinstance(entry, list) or not entry:
        raise SystemExit(
            "{0}: every demo entry must be a non-empty argv array, got {1!r}. "
            "Shell strings are no longer accepted - see meta.json in tools/linuxhealth."
            .format(where, entry))
    for part in entry:
        if not isinstance(part, str):
            raise SystemExit("{0}: argv elements must be strings, got {1!r}".format(where, part))
    program = os.path.basename(entry[0])
    if program not in ALLOWED_BINARIES:
        raise SystemExit(
            "{0}: {1!r} is not an allowed demo program. Allowed: {2}"
            .format(where, program, ", ".join(sorted(ALLOWED_BINARIES))))
    return list(entry)


def _apply_fixture(tmpdir: str, ops, env: dict):
    """Build the demo fixture from declarative operations, never from a shell."""
    if not ops:
        return
    if not isinstance(ops, list):
        raise SystemExit("demo_fixture must be a list of operations")
    for op in ops:
        if not isinstance(op, dict) or len(op) != 1:
            raise SystemExit("demo_fixture entries must be single-key objects, got {0!r}".format(op))
        name, value = next(iter(op.items()))
        if name not in FIXTURE_OPS:
            raise SystemExit(
                "demo_fixture: {0!r} is not a supported operation. Supported: {1}"
                .format(name, ", ".join(sorted(FIXTURE_OPS))))
        if name == "mkdir":
            for path in value:
                os.makedirs(os.path.join(tmpdir, path), exist_ok=True)
        elif name == "touch":
            for path in value:
                full = os.path.join(tmpdir, path)
                os.makedirs(os.path.dirname(full) or tmpdir, exist_ok=True)
                open(full, "a").close()
        elif name == "write":
            full = os.path.join(tmpdir, value["path"])
            os.makedirs(os.path.dirname(full) or tmpdir, exist_ok=True)
            with open(full, "w", encoding="utf-8") as handle:
                handle.write(value.get("text", ""))
        elif name == "append":
            full = os.path.join(tmpdir, value["path"])
            with open(full, "a", encoding="utf-8") as handle:
                handle.write(value.get("text", ""))
        elif name == "random":
            full = os.path.join(tmpdir, value["path"])
            os.makedirs(os.path.dirname(full) or tmpdir, exist_ok=True)
            with open(full, "wb") as handle:
                handle.write(os.urandom(int(value["bytes"])))
        elif name == "copy":
            shutil.copyfile(os.path.join(tmpdir, value["from"]), os.path.join(tmpdir, value["to"]))
        elif name == "run":
            argv = _check_argv(value["argv"], "demo_fixture.run")
            result = subprocess.run(argv, cwd=tmpdir, env=env, shell=False,
                                    capture_output=True, text=True, timeout=180)
            target = value.get("stdout_to")
            if target:
                with open(os.path.join(tmpdir, target), "w", encoding="utf-8") as handle:
                    handle.write(result.stdout or "")
            elif result.returncode != 0:
                raise SystemExit("demo_fixture.run failed: {0}\n{1}".format(argv, result.stderr))


def build_script(tool_dir: pathlib.Path, meta: dict, tmpdir: str):
    """Run the demo commands and return a list of (kind, text) for the renderer."""
    commands = meta.get("demo") or []
    if isinstance(commands, str):
        commands = [commands]
    if not commands:
        raise SystemExit("{0}: meta.json has no 'demo' entry".format(tool_dir))

    src = tool_dir / "src"
    if src.is_dir():
        shutil.copytree(str(src), os.path.join(tmpdir, "src"))

    env = dict(os.environ)
    env["PYTHONPATH"] = os.path.join(tmpdir, "src") + os.pathsep + env.get("PYTHONPATH", "")
    env["COLUMNS"] = "120"
    env["NO_COLOR"] = "1"

    _apply_fixture(tmpdir, meta.get("demo_fixture"), env)

    if meta.get("demo_setup"):
        raise SystemExit(
            "{0}: demo_setup is a shell string and is no longer executed. "
            "Replace it with demo_fixture operations.".format(tool_dir))

    script = []
    last_returncode = 0
    for entry in commands:
        if entry == EXIT_MARKER:
            script.append(("cmd", "echo exit code: {0}".format(last_returncode)))
            script.append(("out", "exit code: {0}".format(last_returncode)))
            continue
        argv = _check_argv(entry, "{0}: demo".format(tool_dir))
        script.append(("cmd", " ".join(argv)))
        result = subprocess.run(argv, cwd=tmpdir, env=env, shell=False,
                                capture_output=True, text=True, timeout=180)
        last_returncode = result.returncode
        output = (result.stdout or "") + (result.stderr or "")
        if not output.strip():
            output = "(no output)"
        for line in wrap(output, 92):
            script.append(("out", line))
    return script


def build_states(script, max_rows: int):
    """One screen state per revealed line, with a scrolling window."""
    shown = []
    states = []
    for kind, text in script:
        if kind == "cmd":
            shown.append(("cmd", "$ " + text))
            states.append(list(shown[-max_rows:]))
        else:
            shown.append(("out", text))
            states.append(list(shown[-max_rows:]))
    return states


def render_state(state, width, height, font, small, title, cursor):
    image = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(image)
    draw.rectangle([0, 0, width, 34], fill=BAR)
    for index, colour in enumerate(DOTS):
        draw.ellipse([16 + index * 20, 12, 28 + index * 20, 24], fill=colour)
    draw.text((width // 2, 17), title, font=small, fill=DIM, anchor="mm")

    y = 52
    for kind, text in state:
        if kind == "cmd":
            draw.text((20, y), text, font=font, fill=PROMPT)
        else:
            draw.text((20, y), text, font=font, fill=TEXT)
        y += 22
    if cursor:
        last = state[-1] if state else ("out", "")
        x = 20 + font.getlength(last[1])
        draw.rectangle([x + 2, y - 22, x + 10, y - 4], fill=TEXT)
    return image


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Render a terminal demo GIF for a tool.")
    parser.add_argument("tool", help="tool folder, e.g. tools/linuxhealth")
    parser.add_argument("--width", type=int, default=900, help="image width (default: 900)")
    parser.add_argument("--max-rows", type=int, default=22, help="visible terminal rows")
    parser.add_argument("--frame-ms", type=int, default=110, help="milliseconds per frame")
    parser.add_argument("--hold-ms", type=int, default=2200, help="how long the final frame stays")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    tool_dir = pathlib.Path(args.tool)
    meta_path = tool_dir / "meta.json"
    if not meta_path.exists():
        raise SystemExit("{0}: no meta.json".format(tool_dir))
    meta = json.loads(meta_path.read_text(encoding="utf-8"))

    font = load_font(15)
    small = load_font(12)
    title = "{0}  -  live demo".format(meta.get("name", tool_dir.name))

    with tempfile.TemporaryDirectory() as tmpdir:
        script = build_script(tool_dir, meta, tmpdir)

    states = build_states(script, args.max_rows)
    height = 52 + 22 * min(len(states[-1]), args.max_rows) + 26

    frames = []
    durations = []
    total = len(states)
    for index, state in enumerate(states):
        image = render_state(state, args.width, height, font, small, title, cursor=index == total - 1)
        frames.append(image.convert("P", palette=Image.ADAPTIVE, colors=64))
        durations.append(args.hold_ms if index == total - 1 else args.frame_ms)

    docs = tool_dir / "screenshots"
    docs.mkdir(exist_ok=True)
    gif_path = docs / "demo.gif"
    png_path = docs / "preview.png"
    frames[0].save(gif_path, save_all=True, append_images=frames[1:],
                   duration=durations, loop=0, optimize=True, disposal=2)
    render_state(states[-1], args.width, height, font, small, title, cursor=False).save(png_path)

    if not args.quiet:
        size_kb = gif_path.stat().st_size / 1024.0
        print("{0}: {1} frames, {2:.0f} KB -> {3}".format(
            meta.get("name", tool_dir.name), len(frames), size_kb, gif_path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
