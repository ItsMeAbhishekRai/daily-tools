"""headers - audit the HTTP security headers a site actually sends.

Fetches one URL (or reads a saved header block from a file or stdin), then scores
the response against the headers that stop a browser doing something you did not
ask it to: script injection, framing, protocol downgrade, referrer leakage,
content sniffing, cross-origin access and cookie theft.

Every point lost is explained. Nothing is exploited and nothing is written: the
tool reads headers, prints a report and stops.

Exit codes: 0 the score met --fail-under, 1 it did not, 2 the input was unusable.
"""
from __future__ import annotations

import argparse
import http.client
import json
import re
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from urllib.parse import urlsplit

VERSION = "0.1.0"
USER_AGENT = "daily-tools-headers/{0} (+https://github.com/ItsMeAbhishekRai/daily-tools)".format(VERSION)

# Bounds. A header block is small; anything bigger is not a header block.
MAX_INPUT_BYTES = 256 * 1024
MAX_REDIRECTS = 5
DEFAULT_TIMEOUT = 10.0
DEFAULT_FAIL_UNDER = 80

# A header field name is a token (RFC 9110 section 5.6.2). Anything else in the
# name position means the input is not a header block.
TOKEN = re.compile(r"^[!#$%&'*+\-.^_`|~0-9A-Za-z]+$")
STATUS_LINE = re.compile(r"^HTTP/\d(?:\.\d)?[ \t]+(\d{3})(?:[ \t]+(.*))?$", re.IGNORECASE)
MAX_AGE = re.compile(r"max-age\s*=\s*(\d+)", re.IGNORECASE)
WIDE_OPEN = re.compile(
    r"\b(camera|microphone|geolocation|usb|payment|display-capture|serial|hid)\s*=\s*\*",
    re.IGNORECASE,
)

# Nothing a server sends is printed raw: control characters are removed, so a
# hostile header value cannot rewrite the terminal, and long values are capped, so
# it cannot flood the report either.
CONTROL = re.compile(r"[\x00-\x08\x0a-\x1f\x7f]")
MAX_VALUE_CHARS = 200

HSTS_MIN_MAX_AGE = 15552000  # 180 days, the low end of what HSTS preload asks for
HSTS_GOOD_MAX_AGE = 31536000  # 1 year

GOOD_REFERRER = {
    "no-referrer",
    "same-origin",
    "strict-origin",
    "strict-origin-when-cross-origin",
}
WEAK_REFERRER = {"origin", "origin-when-cross-origin", "no-referrer-when-downgrade"}
BAD_REFERRER = {"unsafe-url"}

GOOD_COOP = {"same-origin", "same-origin-allow-popups"}
GOOD_CORP = {"same-origin", "same-site"}

LEVEL_ORDER = {"pass": 0, "info": 1, "warning": 2, "error": 3}


class InputError(Exception):
    """The input could not be read, or is not a header block."""


@dataclass
class Finding:
    """One thing the audit noticed, with the level it costs."""

    level: str  # pass | info | warning | error
    text: str


@dataclass
class Check:
    """One scored rule."""

    id: str
    title: str
    weight: int
    applicable: bool = True
    findings: list = field(default_factory=list)

    @property
    def level(self) -> str:
        worst = "pass"
        for finding in self.findings:
            if LEVEL_ORDER[finding.level] > LEVEL_ORDER[worst]:
                worst = finding.level
        return worst

    @property
    def earned(self) -> float:
        level = self.level
        if not self.applicable:
            return 0.0
        if level == "error":
            return 0.0
        if level == "warning":
            return round(self.weight * 0.6, 1)
        return float(self.weight)


def _safe_value(value: str) -> str:
    """Strip control characters and cap the length of anything that gets printed."""
    cleaned = CONTROL.sub("", value)
    if len(cleaned) > MAX_VALUE_CHARS:
        return cleaned[:MAX_VALUE_CHARS] + "..."
    return cleaned


@dataclass
class Response:
    """The headers under audit, and where they came from."""

    source: str
    scheme: str | None
    status: int | None
    reason: str
    headers: list
    redirects: int = 0
    fetched: bool = False

    def __post_init__(self):
        self.source = _safe_value(self.source)
        self.reason = _safe_value(self.reason)
        self.headers = [(name, _safe_value(value)) for name, value in self.headers]

    def get(self, name: str) -> str | None:
        wanted = name.lower()
        for key, value in self.headers:
            if key.lower() == wanted:
                return value
        return None

    def get_all(self, name: str) -> list:
        wanted = name.lower()
        return [value for key, value in self.headers if key.lower() == wanted]


def _blocks(text: str) -> list:
    """Split a saved response into header blocks.

    A block starts at a status line, or at the first header line of a file that
    carries no status line. A blank line followed by anything other than a status
    line ends the header section: the rest is a body, not headers.
    """
    blocks = []
    current = None
    after_blank = False
    for raw in text.split("\n"):
        line = raw.rstrip("\r")
        if not line.strip():
            after_blank = True
            continue
        match = STATUS_LINE.match(line)
        if match:
            current = {
                "status": int(match.group(1)),
                "reason": (match.group(2) or "").strip(),
                "headers": [],
                "skipped": [],
            }
            blocks.append(current)
            after_blank = False
            continue
        if after_blank and blocks:
            break
        after_blank = False
        if current is None:
            current = {"status": None, "reason": "", "headers": [], "skipped": []}
            blocks.append(current)
        if line[0] in " \t" and current["headers"]:
            name, value = current["headers"][-1]
            current["headers"][-1] = (name, value + " " + line.strip())
            continue
        if ":" not in line:
            current["skipped"].append(line)
            continue
        name, value = line.split(":", 1)
        name = name.strip()
        if not TOKEN.match(name):
            current["skipped"].append(line)
            continue
        current["headers"].append((name, value.strip()))
    return blocks


def parse_headers(text: str, source: str) -> Response:
    """Turn a saved header block into a Response, or raise InputError."""
    blocks = _blocks(text)
    if not blocks:
        raise InputError(
            "{0}: no HTTP headers found - expected a saved header block or a URL".format(source)
        )
    final = blocks[-1]
    if not final["headers"]:
        raise InputError("{0}: the last header block is empty".format(source))
    return Response(
        source=source,
        scheme=None,
        status=final["status"],
        reason=final["reason"],
        headers=final["headers"],
        redirects=max(0, len(blocks) - 1),
    )


class _SafeRedirect(urllib.request.HTTPRedirectHandler):
    """Follow redirects only to http(s), and only a bounded number of them."""

    def __init__(self, counter: dict, limit: int):
        self.counter = counter
        self.max_redirections = limit
        super().__init__()

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        scheme = urlsplit(newurl).scheme.lower()
        if scheme not in ("http", "https"):
            raise InputError(
                "refusing a redirect to {0!r}: only http and https are followed".format(newurl)
            )
        self.counter["n"] += 1
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def check_url(url: str) -> None:
    """Reject a URL this tool will not fetch, before any socket is opened."""
    parts = urlsplit(url)
    if parts.scheme.lower() not in ("http", "https"):
        raise InputError(
            "{0!r}: only http and https URLs are fetched, not {1!r}".format(
                url, parts.scheme or "a path"
            )
        )
    if not parts.hostname:
        raise InputError("{0!r}: the URL has no host".format(url))
    if parts.username or parts.password:
        raise InputError(
            "{0!r}: refusing a URL with credentials in it - pass nothing secret in a URL".format(url)
        )


def fetch(url: str, timeout: float = DEFAULT_TIMEOUT, max_redirects: int = MAX_REDIRECTS) -> Response:
    """Fetch one URL and return its headers. The body is never read."""
    check_url(url)
    counter = {"n": 0}
    opener = urllib.request.build_opener(_SafeRedirect(counter, max_redirects))
    request = urllib.request.Request(
        url, method="GET", headers={"User-Agent": USER_AGENT, "Accept": "*/*"}
    )
    status, reason, headers = None, "", []
    try:
        with opener.open(request, timeout=timeout) as answer:
            status = answer.status
            reason = answer.reason or ""
            headers = list(answer.headers.items())
    except urllib.error.HTTPError as exc:
        if 300 <= exc.code < 400:
            # urllib blocks a redirect to a scheme it will not follow, and so does
            # _SafeRedirect. Either way the chain stopped here, and that is a refusal.
            raise InputError(
                "refusing a redirect from {0}: {1}".format(url, exc.reason or exc.msg)
            )
        # A 4xx or 5xx still has headers, and they are worth auditing.
        status = exc.code
        reason = exc.reason or ""
        headers = list(exc.headers.items()) if exc.headers else []
    except urllib.error.URLError as exc:
        raise InputError("could not reach {0}: {1}".format(url, exc.reason))
    except (http.client.HTTPException, OSError) as exc:
        raise InputError("could not read headers from {0}: {1}".format(url, exc))
    if not headers:
        raise InputError("{0}: the server sent no headers".format(url))
    return Response(
        source=url,
        scheme=urlsplit(url).scheme.lower(),
        status=status,
        reason=reason,
        headers=headers,
        redirects=counter["n"],
        fetched=True,
    )


def read_saved(path: str) -> Response:
    """Read a saved header block from a file or stdin, bounded in size."""
    if path == "-":
        data = sys.stdin.buffer.read(MAX_INPUT_BYTES + 1)
        label = "<stdin>"
    else:
        try:
            with open(path, "rb") as handle:
                data = handle.read(MAX_INPUT_BYTES + 1)
        except OSError as exc:
            raise InputError("cannot read {0}: {1}".format(path, exc.strerror or exc))
        label = path
    if len(data) > MAX_INPUT_BYTES:
        raise InputError(
            "{0}: larger than {1} KB - this tool audits header blocks, not documents".format(
                label, MAX_INPUT_BYTES // 1024
            )
        )
    if not data.strip():
        raise InputError("{0}: the input is empty".format(label))
    # Header field values are ISO-8859-1 (RFC 9110 section 5.5), which never fails to decode.
    return parse_headers(data.decode("latin-1"), label)


def _parse_csp(value: str) -> dict:
    """Directive name -> sources, first occurrence winning as the spec says."""
    directives = {}
    for part in value.split(";"):
        pieces = part.split()
        if not pieces:
            continue
        name = pieces[0].lower()
        if name not in directives:
            directives[name] = [piece.lower() for piece in pieces[1:]]
    return directives


def _sources(directives: dict, name: str):
    if name in directives:
        return directives[name]
    return directives.get("default-src")


def _tokens(sources) -> set:
    """CSP quotes its keywords, so 'unsafe-inline' is the keyword unsafe-inline."""
    return {source.strip("'") for source in sources}


def check_csp(response: Response) -> Check:
    check = Check("content-security-policy", "Content-Security-Policy", 20)
    value = response.get("content-security-policy")
    report_only = response.get("content-security-policy-report-only")
    if not value:
        if report_only:
            check.findings.append(
                Finding("error", "only Content-Security-Policy-Report-Only is set, so nothing is "
                                  "blocked - it reports and lets the page run")
            )
        else:
            check.findings.append(
                Finding("error", "the header is missing, so one injected script runs with the "
                                 "page's full privileges")
            )
        return check

    directives = _parse_csp(value)
    scripts = _sources(directives, "script-src")
    if scripts is None:
        check.findings.append(
            Finding("warning", "no script-src and no default-src, so script is unrestricted")
        )
    else:
        tokens = _tokens(scripts)
        if "unsafe-inline" in tokens:
            check.findings.append(
                Finding("warning", "script-src allows 'unsafe-inline', which is most of what CSP "
                                   "is for")
            )
        if "unsafe-eval" in tokens:
            check.findings.append(
                Finding("warning", "script-src allows 'unsafe-eval'")
            )
        for loose in ("*", "http:", "data:", "blob:"):
            if loose in tokens:
                check.findings.append(
                    Finding("warning", "script-src allows {0!r}".format(loose))
                )
    if "object-src" not in directives and "default-src" not in directives:
        check.findings.append(
            Finding("warning", "no object-src and no default-src, so plugin content is allowed "
                               "from anywhere")
        )
    if "frame-ancestors" not in directives and not response.get("x-frame-options"):
        check.findings.append(
            Finding("warning", "no frame-ancestors and no X-Frame-Options, so the page can be "
                               "framed")
        )
    if "upgrade-insecure-requests" not in directives:
        check.findings.append(
            Finding("info", "no upgrade-insecure-requests directive")
        )
    if not check.findings:
        check.findings.append(Finding("pass", "enforced, with no unsafe source in script-src"))
    return check


def check_hsts(response: Response) -> Check:
    check = Check("strict-transport-security", "Strict-Transport-Security", 15)
    if response.scheme == "http":
        check.applicable = False
        check.findings.append(
            Finding("info", "served over plain http, so HSTS cannot be evaluated")
        )
        return check
    value = response.get("strict-transport-security")
    if not value:
        check.findings.append(
            Finding("error", "the header is missing, so the first request over http can be "
                             "intercepted and the browser never pins https")
        )
        return check
    match = MAX_AGE.search(value)
    if not match:
        check.findings.append(Finding("error", "no max-age, so browsers ignore the header"))
        return check
    max_age = int(match.group(1))
    if max_age == 0:
        check.findings.append(
            Finding("error", "max-age=0 tells browsers to forget HSTS - this removes protection")
        )
    elif max_age < HSTS_MIN_MAX_AGE:
        check.findings.append(
            Finding("warning", "max-age is {0}, under the 180-day minimum ({1})".format(
                max_age, HSTS_MIN_MAX_AGE))
        )
    lowered = value.lower()
    if "includesubdomains" not in lowered:
        check.findings.append(
            Finding("warning", "no includeSubDomains, so a subdomain stays downgradable")
        )
    if max_age >= HSTS_GOOD_MAX_AGE and "includesubdomains" in lowered and "preload" not in lowered:
        check.findings.append(
            Finding("info", "no preload token - optional, but it is what browsers ship in their "
                            "HSTS list")
        )
    if not check.findings:
        check.findings.append(Finding("pass", "max-age {0} with includeSubDomains".format(max_age)))
    return check


def check_nosniff(response: Response) -> Check:
    check = Check("x-content-type-options", "X-Content-Type-Options", 8)
    value = response.get("x-content-type-options")
    if not value:
        check.findings.append(
            Finding("error", "the header is missing, so a browser may sniff an uploaded file as "
                             "HTML or script")
        )
    elif value.strip().lower() != "nosniff":
        check.findings.append(
            Finding("warning", "{0!r} is ignored - nosniff is the only value browsers honour".format(
                value.strip()))
        )
    else:
        check.findings.append(Finding("pass", "nosniff"))
    return check


def check_framing(response: Response) -> Check:
    check = Check("frame-ancestors", "Framing protection", 10)
    csp = response.get("content-security-policy")
    ancestors = None
    if csp:
        ancestors = _parse_csp(csp).get("frame-ancestors")
    xfo = response.get("x-frame-options")
    if ancestors:
        check.findings.append(
            Finding("pass", "frame-ancestors {0}".format(" ".join(ancestors)))
        )
        return check
    if not xfo:
        check.findings.append(
            Finding("error", "neither frame-ancestors nor X-Frame-Options is set, so the page can "
                             "be framed and clickjacked")
        )
        return check
    lowered = xfo.strip().lower()
    if lowered in ("deny", "sameorigin"):
        check.findings.append(Finding("pass", "X-Frame-Options: {0}".format(xfo.strip())))
    elif lowered.startswith("allow-from"):
        check.findings.append(
            Finding("warning", "ALLOW-FROM is deprecated and ignored by current browsers - use "
                               "CSP frame-ancestors")
        )
    else:
        check.findings.append(
            Finding("warning", "{0!r} is not a value browsers accept".format(xfo.strip()))
        )
    return check


def check_referrer(response: Response) -> Check:
    check = Check("referrer-policy", "Referrer-Policy", 8)
    value = response.get("referrer-policy")
    if not value:
        check.findings.append(
            Finding("error", "the header is missing, so full URLs leak to other origins in the "
                             "Referer header")
        )
        return check
    # A comma-separated list is a fallback list; the last value a browser understands wins.
    chosen = value.split(",")[-1].strip().lower()
    if chosen in GOOD_REFERRER:
        check.findings.append(Finding("pass", chosen))
    elif chosen in WEAK_REFERRER:
        check.findings.append(
            Finding("warning", "{0!r} still sends the origin (or more) cross-site".format(chosen))
        )
    elif chosen in BAD_REFERRER:
        check.findings.append(
            Finding("error", "{0!r} sends the full URL everywhere, including to http".format(chosen))
        )
    else:
        check.findings.append(
            Finding("warning", "{0!r} is not a policy browsers recognise".format(chosen))
        )
    return check


def check_permissions(response: Response) -> Check:
    check = Check("permissions-policy", "Permissions-Policy", 6)
    value = response.get("permissions-policy")
    if not value:
        check.findings.append(
            Finding("warning", "the header is missing, so powerful features stay available to any "
                               "embedded frame")
        )
        return check
    match = WIDE_OPEN.search(value)
    if match:
        check.findings.append(
            Finding("warning", "{0} is allowed for every origin".format(match.group(1)))
        )
    else:
        check.findings.append(Finding("pass", "present, with no feature open to every origin"))
    return check


def check_coop(response: Response) -> Check:
    check = Check("cross-origin-opener-policy", "Cross-Origin-Opener-Policy", 6)
    value = response.get("cross-origin-opener-policy")
    if not value:
        check.findings.append(
            Finding("warning", "the header is missing, so another window can keep a handle "
                               "on this one")
        )
        return check
    chosen = value.strip().lower()
    if chosen in GOOD_COOP:
        check.findings.append(Finding("pass", chosen))
    else:
        check.findings.append(
            Finding("warning", "{0!r} does not isolate this browsing context".format(chosen))
        )
    return check


def check_corp(response: Response) -> Check:
    check = Check("cross-origin-resource-policy", "Cross-Origin-Resource-Policy", 5)
    value = response.get("cross-origin-resource-policy")
    if not value:
        check.findings.append(
            Finding("warning", "the header is missing, so other sites may embed this resource")
        )
        return check
    chosen = value.strip().lower()
    if chosen in GOOD_CORP:
        check.findings.append(Finding("pass", chosen))
    elif chosen == "cross-origin":
        check.findings.append(
            Finding("info", "cross-origin - an explicit opt-in to being embedded elsewhere")
        )
    else:
        check.findings.append(
            Finding("warning", "{0!r} is not a value browsers recognise".format(chosen))
        )
    return check


def _parse_cookie(raw: str):
    parts = [piece.strip() for piece in raw.split(";")]
    name = parts[0].split("=", 1)[0].strip() or "(unnamed)"
    attrs = {}
    for piece in parts[1:]:
        if not piece:
            continue
        if "=" in piece:
            key, value = piece.split("=", 1)
            attrs[key.strip().lower()] = value.strip().lower()
        else:
            attrs[piece.strip().lower()] = ""
    return name, attrs


def check_cookies(response: Response) -> Check:
    check = Check("cookies", "Cookie flags", 10)
    raw_cookies = response.get_all("set-cookie")
    if not raw_cookies:
        check.applicable = False
        check.findings.append(Finding("info", "no Set-Cookie header, so there is nothing to check"))
        return check
    for raw in raw_cookies:
        name, attrs = _parse_cookie(raw)
        secure = "secure" in attrs
        httponly = "httponly" in attrs
        samesite = attrs.get("samesite")
        # The value is never read or printed: only the name and its flags are.
        if not secure:
            if response.scheme == "http":
                check.findings.append(
                    Finding("warning", "cookie {0}: no Secure (the page was served over http)"
                                       .format(name))
                )
            else:
                check.findings.append(
                    Finding("error", "cookie {0}: no Secure, so it can travel over plain http"
                                     .format(name))
                )
        if not httponly:
            check.findings.append(
                Finding("warning", "cookie {0}: no HttpOnly, so script can read it".format(name))
            )
        if samesite is None:
            check.findings.append(
                Finding("warning", "cookie {0}: no SameSite, so it is sent on cross-site requests"
                                   .format(name))
            )
        elif samesite == "none" and not secure:
            check.findings.append(
                Finding("error", "cookie {0}: SameSite=None without Secure is rejected by current "
                                 "browsers".format(name))
            )
    if not check.findings:
        check.findings.append(
            Finding("pass", "{0} cookie(s), all with Secure, HttpOnly and SameSite".format(
                len(raw_cookies)))
        )
    return check


def check_disclosure(response: Response) -> Check:
    check = Check("information-disclosure", "Version disclosure", 6)
    server = response.get("server")
    if server and re.search(r"\d+\.\d+", server):
        check.findings.append(
            Finding("warning", "Server reveals its version: {0!r}".format(server))
        )
    for header in ("x-powered-by", "x-aspnet-version", "x-generator", "x-runtime"):
        value = response.get(header)
        if value:
            check.findings.append(
                Finding("warning", "{0} reveals {1!r}".format(header, value))
            )
    if not check.findings:
        check.findings.append(Finding("pass", "no version banner in the response"))
    return check


def check_xss_filter(response: Response) -> Check:
    check = Check("x-xss-protection", "X-XSS-Protection", 4)
    value = response.get("x-xss-protection")
    if not value:
        check.findings.append(Finding("pass", "absent, which is the current recommendation"))
    elif value.strip().lower() == "0":
        check.findings.append(Finding("pass", "0 - the legacy filter is explicitly off"))
    else:
        check.findings.append(
            Finding("warning", "{0!r} re-enables a filter that can itself be abused - send 0 or "
                               "nothing".format(value.strip()))
        )
    return check


CHECKS = (
    check_csp,
    check_hsts,
    check_nosniff,
    check_framing,
    check_referrer,
    check_permissions,
    check_coop,
    check_corp,
    check_cookies,
    check_disclosure,
    check_xss_filter,
)


def grade_for(score: int) -> str:
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    if score >= 70:
        return "C"
    if score >= 60:
        return "D"
    return "F"


def audit(response: Response) -> dict:
    """Run every check and return the scored report as plain data."""
    checks = [check(response) for check in CHECKS]
    applicable = sum(check.weight for check in checks if check.applicable)
    earned = sum(check.earned for check in checks if check.applicable)
    score = 100 if applicable == 0 else int(round(100.0 * earned / applicable))
    counts = {"error": 0, "warning": 0, "info": 0}
    for check in checks:
        for finding in check.findings:
            if finding.level in counts:
                counts[finding.level] += 1
    return {
        "source": response.source,
        "fetched": response.fetched,
        "status": response.status,
        "reason": response.reason,
        "redirects": response.redirects,
        "score": score,
        "grade": grade_for(score),
        "applicable_weight": applicable,
        "earned_weight": round(earned, 1),
        "counts": counts,
        "checks": [
            {
                "id": check.id,
                "title": check.title,
                "weight": check.weight,
                "applicable": check.applicable,
                "level": check.level,
                "earned": check.earned,
                "findings": [{"level": f.level, "text": f.text} for f in check.findings],
            }
            for check in checks
        ],
    }


def render_text(report: dict, fail_under: int) -> str:
    """The human report: one line per check, then the score."""
    lines = ["headers {0} - HTTP security header audit".format(VERSION), ""]
    where = report["source"]
    if report["status"] is not None:
        where += "  (HTTP {0}{1})".format(
            report["status"], " " + report["reason"] if report["reason"] else ""
        )
    if report["redirects"]:
        where += "  after {0} redirect(s)".format(report["redirects"])
    lines.append("source: {0}".format(where))
    lines.append("")
    labels = {"pass": "PASS", "info": "NOTE", "warning": "WARN", "error": "FAIL"}
    for check in report["checks"]:
        if not check["applicable"]:
            lines.append("  SKIP  {0:<32} {1}".format(check["id"], "not applicable"))
            continue
        earned = check["earned"]
        earned_text = "{0:g}".format(earned) if earned != int(earned) else "{0:d}".format(int(earned))
        lines.append("  {0}  {1:<32} {2:>3}/{3:<3}".format(
            labels[check["level"]], check["id"], earned_text, check["weight"]))
        for finding in check["findings"]:
            if finding["level"] == "pass":
                continue
            lines.append("        {0}".format(finding["text"]))
    lines.append("")
    lines.append("score {0}/100 - grade {1}".format(report["score"], report["grade"]))
    counts = report["counts"]
    lines.append("{0} error(s), {1} warning(s), {2} note(s)".format(
        counts["error"], counts["warning"], counts["info"]))
    passed = report["score"] >= fail_under
    lines.append("{0} - score is {1} the --fail-under {2}".format(
        "ok" if passed else "below target",
        "at or above" if passed else "under",
        fail_under,
    ))
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="headers",
        description="Audit the HTTP security headers of a URL, or of a saved header block.",
        epilog="Exit codes: 0 the score met --fail-under, 1 it did not, 2 the input was unusable.",
    )
    parser.add_argument(
        "source",
        nargs="?",
        help="an http(s) URL, a file holding a saved header block, or - for stdin",
    )
    parser.add_argument("--json", action="store_true", help="machine-readable report")
    parser.add_argument(
        "--fail-under",
        type=int,
        default=DEFAULT_FAIL_UNDER,
        metavar="N",
        help="exit 1 when the score is below N (default: {0})".format(DEFAULT_FAIL_UNDER),
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_TIMEOUT,
        metavar="SECONDS",
        help="network timeout for a fetched URL (default: {0:g})".format(DEFAULT_TIMEOUT),
    )
    parser.add_argument(
        "--max-redirects",
        type=int,
        default=MAX_REDIRECTS,
        metavar="N",
        help="how many redirects to follow (default: {0})".format(MAX_REDIRECTS),
    )
    args = parser.parse_args(argv)

    if not 0 <= args.fail_under <= 100:
        print("headers: --fail-under must be between 0 and 100", file=sys.stderr)
        return 2
    if not 0 <= args.max_redirects <= 20:
        print("headers: --max-redirects must be between 0 and 20", file=sys.stderr)
        return 2
    if args.timeout <= 0 or args.timeout > 120:
        print("headers: --timeout must be more than 0 and at most 120 seconds", file=sys.stderr)
        return 2

    source = args.source
    if source is None:
        if sys.stdin.isatty():
            parser.print_usage(sys.stderr)
            print("headers: give a URL, a file, or pipe a header block in", file=sys.stderr)
            return 2
        source = "-"

    try:
        if source.startswith("http://") or source.startswith("https://"):
            response = fetch(source, timeout=args.timeout, max_redirects=args.max_redirects)
        else:
            response = read_saved(source)
    except InputError as exc:
        print("headers: {0}".format(exc), file=sys.stderr)
        return 2

    report = audit(response)
    report["fail_under"] = args.fail_under
    report["passes"] = report["score"] >= args.fail_under
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(render_text(report, args.fail_under))
    return 0 if report["passes"] else 1


if __name__ == "__main__":
    sys.exit(main())
