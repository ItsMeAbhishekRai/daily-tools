"""sitemap - validate a sitemap.xml before you submit it.

Reads a sitemap or a sitemap index and reports what is wrong with it: a missing
or malformed ``<loc>``, duplicate entries, an unusable ``<lastmod>``, an
out-of-range ``<priority>``, and the entry and size limits the sitemaps.org
protocol sets.

Nothing is fetched and nothing is written: the file you name is the only thing
this tool reads.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from datetime import date
from urllib.parse import urlsplit

# Limits from the sitemaps.org protocol and Google's sitemap documentation.
MAX_BYTES = 50 * 1024 * 1024
MAX_ENTRIES = 50_000
MAX_URL_LENGTH = 2048

CHANGEFREQ = {"always", "hourly", "daily", "weekly", "monthly", "yearly", "never"}
KNOWN_URL_FIELDS = {"loc", "lastmod", "changefreq", "priority"}
KNOWN_INDEX_FIELDS = {"loc", "lastmod"}
ROOT_KINDS = {"urlset": "url", "sitemapindex": "sitemap"}

# A sitemap never needs a DTD. Refusing one removes the whole entity-expansion
# family (XXE, billion laughs) before the parser is ever handed the document.
DTD = re.compile(rb"<!\s*(DOCTYPE|ENTITY)", re.IGNORECASE)
W3C_DATE = re.compile(
    r"^(\d{4})-(\d{2})-(\d{2})"
    r"(?:T(\d{2}):(\d{2}):(\d{2})(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2}))?$"
)
NUMBER = re.compile(r"^\d+(?:\.\d+)?$")


class SitemapError(Exception):
    """The document could not be read or is not a sitemap at all."""


def tag_name(tag: str) -> str:
    """The local name of a tag, with any XML namespace stripped."""
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def read_document(path, max_bytes: int = MAX_BYTES) -> bytes:
    """Read the document, refusing anything over the protocol's size limit.

    The read is bounded, so a 4 GB file cannot exhaust memory before the size
    check happens.
    """
    if path in (None, "-"):
        stream = getattr(sys.stdin, "buffer", sys.stdin)
        data = stream.read(max_bytes + 1)
        if isinstance(data, str):
            data = data.encode("utf-8", "replace")
    else:
        try:
            with open(path, "rb") as handle:
                data = handle.read(max_bytes + 1)
        except OSError as exc:
            raise SitemapError(str(exc))
    if len(data) > max_bytes:
        raise SitemapError(
            "larger than {0} bytes - the sitemaps.org limit is 50 MB uncompressed".format(
                max_bytes
            )
        )
    return data


def parse(data: bytes):
    """Return (kind, entries) where kind is 'urlset' or 'sitemapindex'.

    Each entry is a dict of field name to value, plus 'unknown' for tags this
    tool does not know about.
    """
    if DTD.search(data):
        raise SitemapError(
            "the document declares a DTD; a sitemap never needs one, and a DTD is "
            "how entity-expansion attacks get in - refused"
        )
    try:
        root = ET.fromstring(data)
    except ET.ParseError as exc:
        raise SitemapError("not well-formed XML: {0}".format(exc))

    kind = tag_name(root.tag)
    if kind not in ROOT_KINDS:
        raise SitemapError(
            "root element is <{0}>, not <urlset> or <sitemapindex>".format(kind)
        )

    child_tag = ROOT_KINDS[kind]
    known = KNOWN_URL_FIELDS if kind == "urlset" else KNOWN_INDEX_FIELDS
    entries = []
    for child in root:
        if tag_name(child.tag) != child_tag:
            continue
        entry = {"unknown": []}
        for field in child:
            name = tag_name(field.tag)
            text = (field.text or "").strip()
            if name in known and name not in entry:
                entry[name] = text
            elif name not in known:
                entry["unknown"].append(name)
        entries.append(entry)
    return kind, entries


def check_loc(value: str):
    """Problems with one <loc> value, as (level, message) pairs."""
    if not value:
        return [("error", "empty <loc>")]
    problems = []
    if any(char.isspace() for char in value):
        problems.append(("error", "<loc> contains whitespace; the URL must be escaped"))
    if len(value) > MAX_URL_LENGTH:
        problems.append(
            ("warning", "<loc> is {0} characters; crawlers may truncate past {1}".format(
                len(value), MAX_URL_LENGTH))
        )
    parts = urlsplit(value)
    if not parts.scheme or not parts.netloc:
        problems.append(
            ("error", "<loc> is not an absolute URL: {0}".format(value))
        )
    elif parts.scheme.lower() not in ("http", "https"):
        problems.append(
            ("error", "<loc> uses the {0} scheme; only http and https are allowed".format(
                parts.scheme))
        )
    return problems


def check_lastmod(value: str):
    """None when the value is a W3C datetime, otherwise the reason it is not."""
    match = W3C_DATE.match(value)
    if not match:
        return "<lastmod> {0!r} is not a W3C datetime (YYYY-MM-DD or YYYY-MM-DDThh:mm:ss+hh:mm)".format(
            value
        )
    year, month, day, hour, minute, second = match.groups()
    try:
        date(int(year), int(month), int(day))
    except ValueError:
        return "<lastmod> {0!r} is not a real date".format(value)
    if hour is not None:
        if int(hour) > 23 or int(minute) > 59 or int(second) > 60:
            return "<lastmod> {0!r} has a time that cannot exist".format(value)
    return None


def check_changefreq(value: str):
    if value.lower() not in CHANGEFREQ:
        return "<changefreq> {0!r} is not one of {1}".format(value, ", ".join(sorted(CHANGEFREQ)))
    return None


def check_priority(value: str):
    if not NUMBER.match(value):
        return "<priority> {0!r} is not a number".format(value)
    number = float(value)
    if not 0.0 <= number <= 1.0:
        return "<priority> {0!r} is outside 0.0-1.0".format(value)
    return None


def validate(kind: str, entries, byte_size: int = 0, max_entries: int = MAX_ENTRIES):
    """Every problem in a parsed sitemap.

    Returns a dict with 'errors', 'warnings', 'hosts' and 'lastmod_count'.
    """
    errors = []
    warnings = []
    seen = {}
    hosts = {}

    for number, entry in enumerate(entries, 1):
        for level, message in check_loc(entry.get("loc", "")):
            (errors if level == "error" else warnings).append(
                {"entry": number, "field": "loc", "message": message}
            )

        loc = entry.get("loc", "")
        if loc:
            if loc in seen:
                errors.append({
                    "entry": number,
                    "field": "loc",
                    "message": "duplicate <loc>, first listed as entry {0}: {1}".format(
                        seen[loc], loc),
                })
            else:
                seen[loc] = number
            host = urlsplit(loc).netloc.lower()
            if host:
                hosts[host] = hosts.get(host, 0) + 1

        if "lastmod" in entry:
            reason = check_lastmod(entry["lastmod"])
            if reason:
                warnings.append({"entry": number, "field": "lastmod", "message": reason})

        if "changefreq" in entry:
            reason = check_changefreq(entry["changefreq"])
            if reason:
                warnings.append({"entry": number, "field": "changefreq", "message": reason})

        if "priority" in entry:
            reason = check_priority(entry["priority"])
            if reason:
                warnings.append({"entry": number, "field": "priority", "message": reason})

        for name in entry.get("unknown", []):
            warnings.append({
                "entry": number,
                "field": name,
                "message": "<{0}> is not a {1} element and will be ignored".format(name, kind),
            })

    if len(entries) > max_entries:
        errors.append({
            "entry": 0,
            "field": "count",
            "message": "{0} entries - the protocol allows {1} per file".format(
                len(entries), max_entries),
        })
    if len(hosts) > 1:
        warnings.append({
            "entry": 0,
            "field": "host",
            "message": "{0} different hosts in one file ({1}); a sitemap may only list "
                       "URLs for hosts you have verified".format(
                           len(hosts), ", ".join(sorted(hosts))),
        })

    return {
        "errors": errors,
        "warnings": warnings,
        "hosts": hosts,
        "lastmod_count": sum(1 for entry in entries if entry.get("lastmod")),
        "byte_size": byte_size,
    }


def render(path: str, kind: str, entries, report: dict, max_issues: int = 20) -> str:
    """The human-readable report, problems first after a one-line summary."""
    size = report.get("byte_size", 0)
    hosts = report.get("hosts", {})
    lines = [
        "{0}: {1}, {2} {3}, {4}".format(
            path, kind, len(entries), "entry" if len(entries) == 1 else "entries",
            _human_bytes(size),
        ),
        "  host{0}  {1}".format(
            "" if len(hosts) == 1 else "s",
            ", ".join("{0} ({1})".format(host, count)
                      for host, count in sorted(hosts.items())) or "none",
        ),
        "  lastmod  {0} of {1}".format(report.get("lastmod_count", 0), len(entries)),
    ]

    shown = 0
    for level, key in (("ERROR", "errors"), ("WARN ", "warnings")):
        for item in report.get(key, []):
            if shown >= max_issues:
                break
            where = "entry {0}".format(item["entry"]) if item["entry"] else "file"
            lines.append("{0}  {1}  {2}".format(level, where, item["message"]))
            shown += 1
    hidden = len(report.get("errors", [])) + len(report.get("warnings", [])) - shown
    if hidden > 0:
        lines.append("... and {0} more (raise --max-issues to see them)".format(hidden))

    lines.append("")
    lines.append("{0} error{1}, {2} warning{3}".format(
        len(report.get("errors", [])),
        "" if len(report.get("errors", [])) == 1 else "s",
        len(report.get("warnings", [])),
        "" if len(report.get("warnings", [])) == 1 else "s",
    ))
    return "\n".join(lines)


def _human_bytes(size: int) -> str:
    if size < 1024:
        return "{0} bytes".format(size)
    if size < 1024 * 1024:
        return "{0:.1f} KB".format(size / 1024.0)
    return "{0:.1f} MB".format(size / (1024.0 * 1024.0))


def check(path, data: bytes, max_entries: int = MAX_ENTRIES) -> dict:
    """Parse and validate in one step, for callers that want the dict."""
    kind, entries = parse(data)
    report = validate(kind, entries, len(data), max_entries)
    report["kind"] = kind
    report["entries"] = len(entries)
    report["path"] = path
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="sitemap",
        description="Validate a sitemap.xml or sitemap index before you submit it.",
    )
    parser.add_argument("path", nargs="?", default="-",
                        help="sitemap file to check (default: stdin)")
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    parser.add_argument("--strict", action="store_true", help="treat warnings as failures")
    parser.add_argument("--max-issues", type=int, default=20,
                        help="how many problems to print (default: 20)")
    parser.add_argument("--version", action="version", version="sitemap 0.1.0")
    args = parser.parse_args(argv)

    label = "stdin" if args.path in (None, "-") else args.path
    try:
        data = read_document(args.path)
        report = check(args.path, data)
    except SitemapError as exc:
        print("sitemap: {0}: {1}".format(label, exc), file=sys.stderr)
        return 2

    if args.json:
        payload = {
            "file": label,
            "kind": report["kind"],
            "entries": report["entries"],
            "bytes": report["byte_size"],
            "hosts": report["hosts"],
            "errors": report["errors"],
            "warnings": report["warnings"],
            "ok": not report["errors"] and not (args.strict and report["warnings"]),
        }
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        _, entries = parse(data)
        print(render(label, report["kind"], entries, report, args.max_issues))

    if report["errors"]:
        return 1
    if args.strict and report["warnings"]:
        return 1
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
