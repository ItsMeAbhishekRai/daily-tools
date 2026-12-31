"""seoaudit - check one page's on-page SEO basics without a browser.

Reads a URL or a local HTML file and reports what a crawler notices first: the
title, the meta description, the heading outline, images without alt text, the
canonical link and the size of the page.

One page, one request: links on the page are counted, never followed. Nothing is
written and nothing but the page you name is fetched.
"""
from __future__ import annotations

import argparse
import json
import sys
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

VERSION = "0.1.0"

MAX_BYTES = 2 * 1024 * 1024  # how much of a page is read, by default
MAX_ISSUES = 50  # how many findings the text report prints
TIMEOUT = 15.0  # seconds
MAX_REDIRECTS = 5

TITLE_MIN, TITLE_MAX = 15, 60
DESC_MIN, DESC_MAX = 50, 160
HEAVY_BYTES = 500 * 1024
HEADINGS = ("h1", "h2", "h3", "h4", "h5", "h6")


class FetchError(Exception):
    """The page could not be read: bad URL, network failure or over the limit."""


class PageParser(HTMLParser):
    """Collects the handful of elements seoaudit checks, and nothing else."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.doctype = False
        self.lang = ""
        self.title = None
        self._title_parts = []
        self._in_title = False
        self.description = None
        self.has_charset = False
        self.has_viewport = False
        self.robots = []
        self.headings = []  # (level, text)
        self._heading = None  # (level, parts)
        self.images = []  # attribute dicts
        self.links = []  # href strings
        self.canonical = None
        self.scripts = 0
        self.styles = 0
        self._text_parts = []
        self._skip_text = 0

    def handle_decl(self, decl: str) -> None:
        if decl.strip().lower().startswith("doctype"):
            self.doctype = True

    def handle_starttag(self, tag: str, attrs) -> None:
        tag = tag.lower()
        attrd = {}
        for key, value in attrs:
            key = (key or "").lower()
            if key and key not in attrd:
                attrd[key] = (value or "").strip()

        if tag == "html":
            if not self.lang:
                self.lang = attrd.get("lang", "")
        elif tag == "title":
            if self.title is None:
                self._in_title = True
                self._title_parts = []
        elif tag == "meta":
            name = attrd.get("name", "").lower()
            if name == "description" and self.description is None:
                self.description = " ".join(attrd.get("content", "").split())
            elif name == "viewport":
                self.has_viewport = True
            elif name == "robots":
                self.robots.append(attrd.get("content", "").lower())
            if attrd.get("charset"):
                self.has_charset = True
            elif (attrd.get("http-equiv", "").lower() == "content-type"
                  and "charset=" in attrd.get("content", "").lower()):
                self.has_charset = True
        elif tag in HEADINGS:
            if self._heading is None:
                self._heading = (int(tag[1]), [])
        elif tag == "img":
            self.images.append(attrd)
        elif tag == "a":
            href = attrd.get("href", "")
            if href:
                self.links.append(href)
        elif tag == "link":
            rel = attrd.get("rel", "").lower().split()
            if "canonical" in rel and self.canonical is None:
                self.canonical = attrd.get("href", "")
        elif tag == "script":
            self.scripts += 1
            self._skip_text += 1
        elif tag == "style":
            self.styles += 1
            self._skip_text += 1
        elif tag in ("br", "p", "div", "li", "tr", "td", "th"):
            self._text_parts.append(" ")

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag == "title" and self._in_title:
            self._in_title = False
            self.title = " ".join("".join(self._title_parts).split())
        elif tag in HEADINGS and self._heading is not None:
            if self._heading[0] == int(tag[1]):
                level, parts = self._heading
                self.headings.append((level, " ".join("".join(parts).split())))
                self._heading = None
        elif tag in ("script", "style") and self._skip_text > 0:
            self._skip_text -= 1

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self._title_parts.append(data)
        if self._heading is not None:
            self._heading[1].append(data)
        if not self._skip_text:
            self._text_parts.append(data)

    def text(self) -> str:
        return " ".join("".join(self._text_parts).split())


def _issue(level: str, check: str, message: str) -> dict:
    return {"level": level, "check": check, "message": message}


def _length_note(value: str, low: int, high: int) -> str:
    size = len(value)
    if size < low:
        return "{0} characters - shorter than the usual {1}-{2}".format(size, low, high)
    if size > high:
        return "{0} characters - longer than the usual {1}-{2}, so it gets cut off".format(
            size, low, high)
    return "{0} characters".format(size)


def analyze(html: str, byte_size: int = 0) -> dict:
    """Every check on one already-decoded page, as a report dict."""
    parser = PageParser()
    parser.feed(html)
    parser.close()

    text = parser.text()
    words = len(text.split()) if text else 0
    title = parser.title
    description = parser.description
    issues = []

    if not parser.doctype:
        issues.append(_issue("warning", "doctype", "no <!DOCTYPE html>; browsers may render in quirks mode"))
    if not parser.lang:
        issues.append(_issue("warning", "lang", "<html> has no lang attribute; screen readers cannot pick a voice"))
    if not parser.has_charset:
        issues.append(_issue("warning", "charset", "no <meta charset>; non-ASCII text can be mis-decoded"))

    if not title:
        issues.append(_issue("error", "title", "no <title> element; search results have no headline to show"))
    else:
        note = _length_note(title, TITLE_MIN, TITLE_MAX)
        if len(title) < TITLE_MIN or len(title) > TITLE_MAX:
            issues.append(_issue("warning", "title", "<title> is " + note))

    if not description:
        issues.append(_issue("warning", "description",
                             "no meta description; search engines will invent one from the page"))
    else:
        note = _length_note(description, DESC_MIN, DESC_MAX)
        if len(description) < DESC_MIN or len(description) > DESC_MAX:
            issues.append(_issue("warning", "description", "meta description is " + note))

    if not parser.has_viewport:
        issues.append(_issue("warning", "viewport", "no viewport meta tag; mobile browsers zoom out the page"))

    h1s = [text for level, text in parser.headings if level == 1]
    if not h1s:
        issues.append(_issue("warning", "h1", "no <h1> on the page; the main topic is unannounced"))
    elif len(h1s) > 1:
        issues.append(_issue("warning", "h1", "{0} <h1> elements; one is the usual rule".format(len(h1s))))
    elif not h1s[0]:
        issues.append(_issue("warning", "h1", "the <h1> is empty"))

    previous = 0
    for index, (level, heading_text) in enumerate(parser.headings):
        if previous and level > previous + 1:
            issues.append(_issue(
                "warning", "headings",
                "heading level jumps from h{0} to h{1} at {2!r}".format(
                    previous, level, heading_text[:40])))
            break
        previous = level

    missing_alt = [image for image in parser.images if "alt" not in image]
    if missing_alt:
        sample = ", ".join(image.get("src", "(no src)")[:40] for image in missing_alt[:3])
        issues.append(_issue(
            "warning", "alt",
            "{0} of {1} images have no alt attribute ({2}{3})".format(
                len(missing_alt), len(parser.images), sample,
                ", ..." if len(missing_alt) > 3 else "")))

    if not parser.canonical:
        issues.append(_issue("info", "canonical", "no <link rel=canonical>; duplicates may compete with this URL"))

    if any("noindex" in value or "none" in value for value in parser.robots):
        issues.append(_issue("info", "robots", "meta robots says noindex; search engines will not list this page"))

    if byte_size > HEAVY_BYTES:
        issues.append(_issue(
            "warning", "size",
            "HTML is {0:.0f} KB - over {1} KB of markup slows first paint".format(
                byte_size / 1024.0, HEAVY_BYTES // 1024)))
    if byte_size > 20 * 1024 and words < 50:
        issues.append(_issue(
            "info", "size",
            "{0} words of text in {1:.0f} KB of HTML".format(words, byte_size / 1024.0)))

    external = 0
    for href in parser.links:
        lowered = href.lower()
        if lowered.startswith("http://") or lowered.startswith("https://") or lowered.startswith("//"):
            external += 1

    errors = sum(1 for item in issues if item["level"] == "error")
    warnings = sum(1 for item in issues if item["level"] == "warning")
    infos = sum(1 for item in issues if item["level"] == "info")
    return {
        "source": "",
        "bytes": byte_size,
        "title": title,
        "title_length": len(title) if title else 0,
        "description": description,
        "description_length": len(description) if description else 0,
        "headings": [{"level": level, "text": heading_text} for level, heading_text in parser.headings],
        "h1_count": len(h1s),
        "images": len(parser.images),
        "images_missing_alt": len(missing_alt),
        "canonical": parser.canonical,
        "links": len(parser.links),
        "external_links": external,
        "scripts": parser.scripts,
        "styles": parser.styles,
        "words": words,
        "issues": issues,
        "errors": errors,
        "warnings": warnings,
        "infos": infos,
        "ok": errors == 0,
    }


class _SafeRedirects(HTTPRedirectHandler):
    """Follow a few redirects, but never to a scheme other than http(s)."""

    max_redirections = MAX_REDIRECTS

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        scheme = urlsplit(newurl).scheme.lower()
        if scheme not in ("http", "https"):
            raise FetchError("refused a redirect to a non-http(s) URL: {0}".format(newurl))
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url: str, timeout: float = TIMEOUT, max_bytes: int = MAX_BYTES):
    """GET one http(s) URL, bounded by max_bytes. Returns (bytes, charset)."""
    parts = urlsplit(url)
    if parts.scheme.lower() not in ("http", "https") or not parts.netloc:
        raise FetchError("only http and https URLs can be fetched: {0}".format(url))
    request = Request(url, headers={
        "User-Agent": "seoaudit/{0} (+https://github.com/ItsMeAbhishekRai/daily-tools)".format(VERSION),
        "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.5",
    })
    opener = build_opener(_SafeRedirects)
    try:
        with opener.open(request, timeout=timeout) as response:
            final = response.geturl()
            if urlsplit(final).scheme.lower() not in ("http", "https"):
                raise FetchError("the response came from a non-http(s) URL: {0}".format(final))
            declared = response.headers.get("Content-Length")
            if declared and declared.strip().isdigit() and int(declared) > max_bytes:
                raise FetchError(
                    "page declares {0} bytes, over the {1} byte limit; raise --max-bytes".format(
                        int(declared), max_bytes))
            data = response.read(max_bytes + 1)
            charset = response.headers.get_content_charset() or ""
    except FetchError:
        raise
    except HTTPError as exc:
        raise FetchError("HTTP {0} {1}".format(exc.code, exc.reason))
    except URLError as exc:
        raise FetchError("could not reach the page: {0}".format(exc.reason))
    except (OSError, ValueError) as exc:
        raise FetchError(str(exc))
    if len(data) > max_bytes:
        raise FetchError(
            "page is larger than the {0} byte limit; raise --max-bytes".format(max_bytes))
    return data, charset


def read_document(source: str, max_bytes: int = MAX_BYTES, timeout: float = TIMEOUT):
    """Read a URL, a file path or stdin ('-'), never more than max_bytes."""
    if source in (None, "-"):
        stream = getattr(sys.stdin, "buffer", sys.stdin)
        data = stream.read(max_bytes + 1)
        if isinstance(data, str):
            data = data.encode("utf-8", "replace")
        if len(data) > max_bytes:
            raise FetchError("input is larger than the {0} byte limit; raise --max-bytes".format(max_bytes))
        return data, ""

    lowered = source.lower()
    if lowered.startswith("http://") or lowered.startswith("https://"):
        return fetch(source, timeout=timeout, max_bytes=max_bytes)
    if "://" in source:
        raise FetchError("only http and https URLs can be fetched: {0}".format(source))

    try:
        with open(source, "rb") as handle:
            data = handle.read(max_bytes + 1)
    except OSError as exc:
        raise FetchError(str(exc))
    if len(data) > max_bytes:
        raise FetchError("file is larger than the {0} byte limit; raise --max-bytes".format(max_bytes))
    return data, ""


def decode(data: bytes, charset: str = "") -> str:
    """Decode the page with its declared charset, falling back to UTF-8."""
    candidates = []
    if charset:
        candidates.append(charset)
    candidates.append("utf-8")
    for encoding in candidates:
        try:
            return data.decode(encoding)
        except (LookupError, UnicodeDecodeError):
            continue
    return data.decode("utf-8", "replace")


def render(report: dict, max_issues: int = MAX_ISSUES) -> str:
    """The human-readable report: page summary, then findings, then counts."""
    title = report.get("title")
    description = report.get("description")
    lines = [
        "{0}: {1}, {2} words, {3} heading{4}, {5} image{6}, {7} link{8}".format(
            report.get("source") or "page",
            _size(report.get("bytes", 0)),
            report.get("words", 0),
            len(report.get("headings", [])),
            "" if len(report.get("headings", [])) == 1 else "s",
            report.get("images", 0),
            "" if report.get("images", 0) == 1 else "s",
            report.get("links", 0),
            "" if report.get("links", 0) == 1 else "s",
        ),
        "  title        {0}".format(
            "{0} ({1} chars)".format(title, report.get("title_length", 0)) if title else "MISSING"),
        "  description  {0}".format(
            "{0} ({1} chars)".format(_shorten(description, 70), report.get("description_length", 0))
            if description else "MISSING"),
        "  h1           {0}".format(report.get("h1_count", 0)),
        "  canonical    {0}".format(report.get("canonical") or "no"),
    ]

    issues = report.get("issues", [])
    for item in issues[:max(0, max_issues)]:
        lines.append("{0:<7}  {1:<12} {2}".format(
            item["level"].upper(), item["check"], item["message"]))
    hidden = len(issues) - min(len(issues), max(0, max_issues))
    if hidden > 0:
        lines.append("... and {0} more (raise --max-issues to see them)".format(hidden))

    lines.append("")
    lines.append("{0} error{1}, {2} warning{3}, {4} info".format(
        report.get("errors", 0), "" if report.get("errors", 0) == 1 else "s",
        report.get("warnings", 0), "" if report.get("warnings", 0) == 1 else "s",
        report.get("infos", 0)))
    return "\n".join(lines)


def _size(byte_size: int) -> str:
    if byte_size < 1024:
        return "{0} bytes".format(byte_size)
    return "{0:.0f} KB".format(byte_size / 1024.0)


def _shorten(text, limit: int) -> str:
    if text is None:
        return ""
    return text if len(text) <= limit else text[:limit - 3] + "..."


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="seoaudit",
        description="Audit one page's on-page SEO basics: title, description, "
                    "headings, alt text and size.",
    )
    parser.add_argument("source", nargs="?", default="-",
                        help="http(s) URL, local HTML file, or - for stdin (default)")
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    parser.add_argument("--strict", action="store_true", help="treat warnings as failures")
    parser.add_argument("--max-bytes", type=int, default=MAX_BYTES,
                        help="stop reading after this many bytes (default: {0})".format(MAX_BYTES))
    parser.add_argument("--timeout", type=float, default=TIMEOUT,
                        help="seconds to wait for the server (default: {0})".format(TIMEOUT))
    parser.add_argument("--max-issues", type=int, default=MAX_ISSUES,
                        help="how many findings to print (default: {0})".format(MAX_ISSUES))
    parser.add_argument("--version", action="version", version="seoaudit " + VERSION)
    args = parser.parse_args(argv)

    if args.max_bytes <= 0:
        parser.error("--max-bytes must be a positive number of bytes")
    if not args.timeout > 0:
        parser.error("--timeout must be greater than zero")
    if args.max_issues < 0:
        parser.error("--max-issues cannot be negative")

    label = "stdin" if args.source in (None, "-") else args.source
    try:
        data, charset = read_document(args.source, args.max_bytes, args.timeout)
    except FetchError as exc:
        print("seoaudit: {0}: {1}".format(label, exc), file=sys.stderr)
        return 2

    report = analyze(decode(data, charset), len(data))
    report["source"] = label

    if args.json:
        payload = dict(report)
        payload["ok"] = report["errors"] == 0 and not (args.strict and report["warnings"])
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(render(report, args.max_issues))

    if report["errors"]:
        return 1
    if args.strict and report["warnings"]:
        return 1
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
