"""minifier - strip whitespace and comments from HTML and CSS, with a size report.

Reads one HTML or CSS file (or stdin), removes comments and needless whitespace,
and reports how many bytes that saved. The parts of a document where whitespace
is content - <pre>, <textarea>, <script>, <style> - are copied through untouched,
so the minified page still renders the way the source did.

Nothing is fetched, executed or sent anywhere: the only file read is the one you
name, and the only file written is the one you name with -o.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

MAX_BYTES = 10 * 1024 * 1024

# Elements whose text content is significant and must not be reflowed.
RAW_TEXT = {"script", "style", "textarea", "pre"}

TAG_NAME = re.compile(r"[A-Za-z][A-Za-z0-9:-]*")
WHITESPACE = re.compile(r"\s+")
SPACING = "{}:;,>"


class MinifyError(Exception):
    """The input could not be read or decoded."""


def detect_type(text: str, path=None) -> str:
    """Guess 'html' or 'css' from the file extension, then from the content."""
    if path:
        lower = str(path).lower()
        if lower.endswith((".html", ".htm")):
            return "html"
        if lower.endswith(".css"):
            return "css"
    head = text.lstrip()[:512].lower()
    if head.startswith("<") or "<!doctype" in head or "<html" in head:
        return "html"
    return "css"


def _scan_tag(text: str, start: int) -> int:
    """Index just past the '>' that closes the tag starting at ``start``, or -1."""
    index = start + 1
    quote = None
    length = len(text)
    while index < length:
        char = text[index]
        if quote:
            if char == quote:
                quote = None
        elif char in "\"'":
            quote = char
        elif char == ">":
            return index + 1
        index += 1
    return -1


def _minify_start_tag(tag: str) -> str:
    """Collapse whitespace inside a start tag, keeping quoted values verbatim."""
    inner = tag[1:-1]
    out = []
    index = 0
    length = len(inner)
    quote = None
    pending_space = False
    while index < length:
        char = inner[index]
        if quote:
            out.append(char)
            if char == quote:
                quote = None
            index += 1
            continue
        if char in "\"'":
            if pending_space and out and out[-1] not in ("=", "/", " "):
                out.append(" ")
            pending_space = False
            quote = char
            out.append(char)
            index += 1
            continue
        if char.isspace():
            pending_space = True
            index += 1
            continue
        if char == "=":
            while out and out[-1] == " ":
                out.pop()
            pending_space = False
            out.append("=")
            index += 1
            continue
        if char == "/":
            # A slash closes the tag (or separates a path in an unquoted value);
            # either way the whitespace in front of it is never needed.
            while out and out[-1] == " ":
                out.pop()
            pending_space = False
            out.append("/")
            index += 1
            continue
        if pending_space and out and out[-1] not in ("=", " "):
            out.append(" ")
        pending_space = False
        out.append(char)
        index += 1
    while out and out[-1] == " ":
        out.pop()
    return "<" + "".join(out) + ">"


def _minify_end_tag(tag: str) -> str:
    return "</" + tag[2:-1].strip() + ">"


def _find_close(text: str, start: int, name: str) -> int:
    """Start of the closing tag that ends a raw-text element, or -1."""
    pattern = re.compile(r"</\s*" + re.escape(name) + r"(?=[\s>])", re.IGNORECASE)
    match = pattern.search(text, start)
    return match.start() if match else -1


def _minify_text(segment: str, aggressive: bool) -> str:
    collapsed = WHITESPACE.sub(" ", segment)
    if collapsed == " ":
        # Whitespace on its own between two tags. Kept as one space by default,
        # because dropping it changes the rendering of inline elements.
        return "" if aggressive else " "
    return collapsed


def minify_html(text: str, aggressive: bool = False) -> str:
    """Remove HTML comments and needless whitespace, leaving raw-text blocks alone."""
    out = []
    last_was_text = False

    def emit_text(piece: str) -> None:
        nonlocal last_was_text
        if not piece:
            return
        if last_was_text and out:
            # Two text runs become neighbours once a comment between them is
            # gone; collapse the space that meets at their seam.
            if out[-1].endswith(" ") and piece.startswith(" "):
                piece = piece[1:]
            out[-1] += piece
        else:
            out.append(piece)
        last_was_text = True

    def emit_markup(piece: str) -> None:
        nonlocal last_was_text
        out.append(piece)
        last_was_text = False

    index = 0
    length = len(text)
    while index < length:
        lt = text.find("<", index)
        if lt == -1:
            emit_text(_minify_text(text[index:], aggressive))
            break
        if lt > index:
            emit_text(_minify_text(text[index:lt], aggressive))

        if text.startswith("<!--", lt):
            end = text.find("-->", lt + 4)
            if end == -1:
                # Unterminated comment: leave the rest untouched rather than
                # guessing where it was meant to stop.
                emit_markup(text[lt:])
                break
            comment = text[lt:end + 3]
            if comment[:5].lower() == "<!--[":
                emit_markup(comment)  # conditional comment for old IE: kept
            index = end + 3
            continue

        if text.startswith("<!", lt) or text.startswith("<?", lt):
            end = _scan_tag(text, lt)
            if end == -1:
                emit_markup(text[lt:])
                break
            emit_markup(text[lt:end])
            index = end
            continue

        if text.startswith("</", lt):
            end = _scan_tag(text, lt)
            if end == -1:
                emit_markup(text[lt:])
                break
            emit_markup(_minify_end_tag(text[lt:end]))
            index = end
            continue

        match = TAG_NAME.match(text, lt + 1)
        if not match:
            emit_text("<")
            index = lt + 1
            continue

        end = _scan_tag(text, lt)
        if end == -1:
            emit_markup(text[lt:])
            break
        tag = text[lt:end]
        name = match.group(0).lower()
        emit_markup(_minify_start_tag(tag))
        index = end

        if name in RAW_TEXT and not tag.rstrip().endswith("/>"):
            close = _find_close(text, index, name)
            if close == -1:
                emit_markup(text[index:])
                break
            emit_markup(text[index:close])
            index = close
    return "".join(out).strip()


def minify_css(text: str) -> str:
    """Remove CSS comments and needless whitespace, keeping strings intact."""
    out = []
    index = 0
    length = len(text)
    pending_space = False
    while index < length:
        char = text[index]
        if char in "\"'":
            if pending_space and out and out[-1] not in SPACING:
                out.append(" ")
            pending_space = False
            end = index + 1
            while end < length:
                if text[end] == "\\":
                    end += 2
                    continue
                if text[end] == char:
                    end += 1
                    break
                end += 1
            out.append(text[index:end])
            index = end
            continue
        if char == "/" and index + 1 < length and text[index + 1] == "*":
            end = text.find("*/", index + 2)
            if end == -1:
                out.append(text[index:])
                break
            index = end + 2
            continue
        if char.isspace():
            pending_space = True
            index += 1
            continue
        if char == "}":
            while out and out[-1] == " ":
                out.pop()
            if out and out[-1] == ";":
                out.pop()
            out.append("}")
            pending_space = False
            index += 1
            continue
        if char in SPACING:
            while out and out[-1] == " ":
                out.pop()
            out.append(char)
            pending_space = False
            index += 1
            continue
        if pending_space and out and out[-1] not in SPACING:
            out.append(" ")
        pending_space = False
        out.append(char)
        index += 1
    return "".join(out).strip()


def make_stats(name: str, kind: str, original: str, minified: str) -> dict:
    original_bytes = len(original.encode("utf-8"))
    minified_bytes = len(minified.encode("utf-8"))
    saved = original_bytes - minified_bytes
    percent = round(saved * 100.0 / original_bytes, 1) if original_bytes else 0.0
    return {
        "input": name,
        "type": kind,
        "original_bytes": original_bytes,
        "minified_bytes": minified_bytes,
        "saved_bytes": saved,
        "saved_percent": percent,
    }


def format_report(stats: dict) -> str:
    return "{input}: {type}, {original_bytes} -> {minified_bytes} bytes, saved {saved_bytes} ({saved_percent:.1f}%)".format(
        **stats
    )


def read_text(path, max_bytes=None) -> str:
    """Read the input, bounded, as UTF-8."""
    if max_bytes is None:
        max_bytes = MAX_BYTES
    if path in (None, "-"):
        stream = getattr(sys.stdin, "buffer", None)
        if stream is not None:
            data = stream.read(max_bytes + 1)
        else:
            data = sys.stdin.read(max_bytes + 1)
            if isinstance(data, str):
                data = data.encode("utf-8", "replace")
    else:
        try:
            with open(path, "rb") as handle:
                data = handle.read(max_bytes + 1)
        except OSError as exc:
            raise MinifyError(str(exc))
    if len(data) > max_bytes:
        raise MinifyError(
            "input is larger than the {0} byte limit ({1} MB)".format(max_bytes, max_bytes // (1024 * 1024))
        )
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise MinifyError("input is not valid UTF-8 (byte {0})".format(exc.start))
    if text.startswith("\ufeff"):
        text = text[1:]
    return text


def same_file(first: str, second: str) -> bool:
    try:
        return os.path.samefile(first, second)
    except OSError:
        return os.path.abspath(first) == os.path.abspath(second)


def write_report(stats: dict, as_json: bool, stream) -> None:
    if as_json:
        stream.write(json.dumps(stats, sort_keys=True) + "\n")
    else:
        stream.write(format_report(stats) + "\n")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="minifier",
        description="Strip whitespace and comments from HTML and CSS, and report the bytes saved.",
    )
    parser.add_argument("file", nargs="?", help="HTML or CSS file (default: stdin)")
    parser.add_argument("-t", "--type", choices=("auto", "html", "css"), default="auto",
                        help="input type (default: guess from the extension, then the content)")
    parser.add_argument("-o", "--output", help="write the minified result to this file")
    parser.add_argument("--aggressive", action="store_true",
                        help="HTML: also drop whitespace-only text between tags")
    parser.add_argument("--check", action="store_true",
                        help="write nothing; exit 1 if the input is not already minified")
    parser.add_argument("--json", action="store_true", help="print the size report as JSON")
    parser.add_argument("--version", action="version", version="minifier 0.1.0")
    args = parser.parse_args(argv)

    if args.check and args.output:
        print("minifier: --check does not write output; drop --output", file=sys.stderr)
        return 2

    try:
        text = read_text(args.file)
    except MinifyError as exc:
        print("minifier: {0}".format(exc), file=sys.stderr)
        return 2

    kind = args.type if args.type != "auto" else detect_type(text, args.file)
    if kind == "html":
        minified = minify_html(text, aggressive=args.aggressive)
    else:
        minified = minify_css(text)

    stats = make_stats(args.file or "stdin", kind, text, minified)

    if args.check:
        write_report(stats, args.json, sys.stderr)
        return 0 if minified == text else 1

    if args.output:
        if args.file not in (None, "-") and same_file(args.file, args.output):
            print("minifier: refusing to overwrite the input file; choose another output path",
                  file=sys.stderr)
            return 2
        try:
            with open(args.output, "w", encoding="utf-8", newline="") as handle:
                handle.write(minified)
        except OSError as exc:
            print("minifier: {0}".format(exc), file=sys.stderr)
            return 2
        write_report(stats, args.json, sys.stdout)
        return 0

    print(minified)
    write_report(stats, args.json, sys.stderr)
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
