"""phishingurl - score a URL for phishing signals, offline, and explain every point.

Nothing is fetched. The URL is split, each part is compared against a small set
of known tricks, and every point added to the score is printed with the reason
it was added. A score is a hint, not a verdict: read the reasons.

The checks are static by design. There is no network call, no DNS lookup, no
child process and no file written - the only input is the URL you pass in.
"""
from __future__ import annotations

import argparse
import ipaddress
import json
import pathlib
import re
import sys
from urllib.parse import urlsplit

VERSION = "0.1.0"

# --- bounds -----------------------------------------------------------------
# A URL longer than this is refused rather than analysed: browsers stop at about
# 2048 characters, so anything past it is noise.
MAX_URL_LENGTH = 2048
# How many URLs one run will score.
MAX_URLS = 5000
# How many bytes are read from stdin or --from-file.
MAX_INPUT_BYTES = 1024 * 1024

# --- knowledge tables -------------------------------------------------------
# Second-level public suffixes this tool knows about. There is no public suffix
# list in the standard library, so the common ones are listed here: without it
# "sbi.co.in" would be read as the registrable domain "co.in".
MULTI_SUFFIXES = {
    "co.in", "org.in", "net.in", "ac.in", "gov.in", "edu.in", "firm.in",
    "gen.in", "ind.in", "nic.in", "res.in",
    "co.uk", "org.uk", "ac.uk", "gov.uk", "me.uk",
    "com.au", "net.au", "org.au", "co.nz", "co.za", "co.jp", "co.kr",
    "com.br", "com.cn", "com.mx", "com.sg", "com.my", "com.tr", "com.pk",
    "com.bd", "com.np", "com.lk", "co.id", "co.il", "com.ar", "com.ph",
    "com.vn", "com.eg", "com.ng", "com.ua",
}

# Top-level domains that appear in a large share of phishing campaigns.
SUSPICIOUS_TLDS = {
    "tk", "ml", "ga", "cf", "gq", "top", "xyz", "click", "link", "work",
    "buzz", "rest", "cam", "icu", "zip", "mov", "country", "kim", "loan",
    "men", "review", "science", "stream", "download", "racing", "party",
    "date", "faith", "accountant", "webcam", "pw", "cc", "ws",
}

# Words that show up in credential-harvesting URLs far more than in normal ones.
KEYWORDS = (
    "login", "log-in", "signin", "sign-in", "verify", "verification",
    "secure", "security", "account", "update", "confirm", "password",
    "passwd", "banking", "wallet", "billing", "invoice", "support",
    "recover", "unlock", "webscr", "authenticate", "session", "customer",
)

# File types a link should not silently download.
RISKY_EXTENSIONS = (
    ".exe", ".scr", ".bat", ".cmd", ".com", ".msi", ".apk", ".jar",
    ".hta", ".vbs", ".ps1", ".zip", ".rar", ".7z", ".iso", ".docm", ".xlsm",
)

# Brand names commonly impersonated. A brand inside the host is fine on its own
# domain and a red flag anywhere else.
BRANDS = (
    "paypal", "apple", "icloud", "google", "gmail", "microsoft", "outlook",
    "amazon", "facebook", "instagram", "whatsapp", "netflix", "linkedin",
    "dropbox", "adobe", "dhl", "fedex", "sbi", "hdfc", "icici", "axis",
    "paytm", "phonepe", "gpay", "flipkart", "myntra", "irctc", "epfo",
    "uidai", "aadhaar", "incometax", "nse", "zerodha", "groww",
)

CONTROL = re.compile(r"[\x00-\x1f\x7f]")
SCHEME_PREFIX = re.compile(r"^([a-zA-Z][a-zA-Z0-9+.\-]*):")
# Schemes a browser will act on but that are not a web page fetch.
NON_HTTP_SCHEMES = {
    "javascript", "vbscript", "data", "file", "mailto", "blob", "about",
    "chrome", "ftp", "ftps", "ws", "wss", "sms", "tel",
}
WHITESPACE = re.compile(r"\s")
HOST_SPLIT = re.compile(r"[^a-z0-9]+")


def safe(text: str) -> str:
    """Make untrusted text safe to print on a terminal.

    A URL may carry ANSI escapes or a carriage return that rewrites the line it
    was printed on. Control characters are shown as their escape instead.
    """
    return CONTROL.sub(lambda m: "\\x{0:02x}".format(ord(m.group(0))), text)


def risk_for(score: int) -> str:
    """Turn a 0-100 score into one of four words."""
    if score >= 70:
        return "high"
    if score >= 40:
        return "medium"
    if score >= 15:
        return "low"
    return "none"


def registrable_domain(host: str) -> str:
    """The domain a registrant controls: the last two labels, or three for co.in."""
    labels = [label for label in host.lower().strip(".").split(".") if label]
    if len(labels) < 2:
        return host.lower().strip(".")
    if len(labels) >= 3 and ".".join(labels[-2:]) in MULTI_SUFFIXES:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def _is_ip(host: str) -> bool:
    try:
        ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        return False
    return True


def analyze(url: str) -> dict:
    """Score one URL. Raises ValueError when the string cannot be read as one."""
    raw = url.strip()
    if not raw:
        raise ValueError("empty URL")
    if len(raw) > MAX_URL_LENGTH:
        raise ValueError("longer than {0} characters".format(MAX_URL_LENGTH))

    signals = []

    def add(points: int, reason: str) -> None:
        signals.append({"points": points, "reason": reason})

    # "example.com:8080/x" has no scheme even though a colon appears in it, so a
    # scheme is only believed when it is a real one or when "://" is present.
    declared = SCHEME_PREFIX.match(raw)
    declared = declared.group(1).lower() if declared else ""
    assumed_http = "://" not in raw and declared not in NON_HTTP_SCHEMES
    candidate = "http://" + raw if assumed_http else raw
    try:
        parts = urlsplit(candidate)
    except ValueError:
        raise ValueError("not a parseable URL")

    scheme = (parts.scheme or "").lower()
    netloc = parts.netloc or ""
    host = (parts.hostname or "").lower().rstrip(".")
    if not host:
        if scheme and scheme not in ("http", "https"):
            add(40, "unusual scheme {0}:// - not a web page".format(scheme))
            return _result(raw, signals)
        raise ValueError("no host in the URL")

    # --- scheme ---------------------------------------------------------
    if assumed_http:
        add(8, "no scheme given; read as http://")
    elif scheme == "http":
        add(12, "plain http: the page is served without TLS")
    elif scheme != "https":
        add(40, "unusual scheme {0}:// - not a web page".format(scheme))

    # --- how the authority is written -----------------------------------
    if "@" in netloc:
        add(30, "userinfo before the host: browsers ignore everything before '@'")
    if "\\" in candidate:
        add(15, "backslash in the URL: browsers turn it into '/' and can land on another host")
    if "%" in netloc:
        add(20, "percent-encoded character in the host")
    if CONTROL.search(raw):
        add(15, "control character in the URL")
    if WHITESPACE.search(raw):
        add(10, "whitespace inside the URL")
    try:
        port = parts.port
    except ValueError:
        port = None
        add(10, "port in the authority is not a number")
    if port is not None and port not in (80, 443):
        add(8, "non-standard port: {0}".format(port))

    # --- the host itself -------------------------------------------------
    if _is_ip(host):
        add(25, "IP address as the host: {0}".format(host))
    else:
        if host.startswith("xn--") or ".xn--" in host:
            add(20, "punycode host (xn--): the real name is hidden behind an IDN encoding")
        elif any(ord(char) > 127 for char in host):
            add(20, "non-ASCII character in the host: homograph risk")
        digits = sum(1 for char in host if char.isdigit())
        if digits >= 3:
            add(6, "{0} digits in the host name".format(digits))

    labels = [label for label in host.split(".") if label]
    domain = registrable_domain(host)
    sub_labels = len(labels) - len(domain.split("."))
    if sub_labels >= 3:
        add(12, "{0} subdomains in front of {1}".format(sub_labels, domain))
    hyphens = host.count("-")
    if hyphens >= 3:
        add(10, "{0} hyphens in the host name".format(hyphens))
    if len(host) > 40:
        add(8, "long host name: {0} characters".format(len(host)))
    if len(labels) >= 2 and labels[-1] in SUSPICIOUS_TLDS:
        add(12, "TLD .{0} carries a lot of phishing".format(labels[-1]))

    # A brand is matched as a whole token, the way "paypal" is a token in
    # "paypal.com.account-verify.tk" and in "paypal-secure.xyz". Matching inside
    # a longer word would flag innocent hosts such as "maxis.example.com".
    host_tokens = [token for token in HOST_SPLIT.split(host) if token]
    first_label = domain.split(".")[0] if domain else ""
    for brand in BRANDS:
        if brand in host_tokens and first_label != brand:
            add(25, 'brand name "{0}" in the host, but the domain is {1}'
                .format(brand, domain))
            break

    # --- the rest of the URL ---------------------------------------------
    haystack = (host + parts.path + "?" + parts.query).lower()
    hits = [word for word in KEYWORDS if word in haystack]
    if hits:
        add(min(24, 8 * len(hits)),
            "phishing keywords in the URL: {0}".format(", ".join(hits[:5])))

    if len(raw) > 200:
        add(12, "very long URL: {0} characters".format(len(raw)))
    elif len(raw) > 100:
        add(8, "long URL: {0} characters".format(len(raw)))

    path = parts.path.lower()
    for extension in RISKY_EXTENSIONS:
        if path.endswith(extension):
            add(12, "links straight to a {0} download".format(extension))
            break

    query = parts.query.lower()
    if ("http%3a" in query or "https%3a" in query
            or "http://" in query or "https://" in query):
        add(10, "another URL inside the query string: a redirect link")

    return _result(raw, signals)


def _result(raw: str, signals: list) -> dict:
    total = min(100, sum(signal["points"] for signal in signals))
    ordered = sorted(signals, key=lambda signal: -signal["points"])
    return {"url": raw, "score": total, "risk": risk_for(total), "signals": ordered}


def render_text(results: list) -> str:
    """Human-readable report. Every untrusted string goes through safe()."""
    lines = []
    counts = {"high": 0, "medium": 0, "low": 0, "none": 0}
    errors = 0
    for result in results:
        if "error" in result:
            errors += 1
            lines.append(safe(result["url"]))
            lines.append("  skipped: {0}".format(safe(result["error"])))
            continue
        counts[result["risk"]] += 1
        lines.append(safe(result["url"]))
        lines.append("  score {0}/100  risk {1}".format(result["score"], result["risk"]))
        if not result["signals"]:
            lines.append("  no signals")
        for signal in result["signals"]:
            lines.append("    +{0:<3} {1}".format(signal["points"], safe(signal["reason"])))
    scored = sum(counts.values())
    if scored > 1 or errors:
        lines.append("")
        lines.append("{0} URL(s) checked - {1} high, {2} medium, {3} low, {4} none"
                     .format(scored, counts["high"], counts["medium"],
                             counts["low"], counts["none"]))
        if errors:
            lines.append("{0} URL(s) skipped".format(errors))
    return "\n".join(lines)


def render_json(results: list) -> str:
    counts = {"high": 0, "medium": 0, "low": 0, "none": 0}
    errors = 0
    for result in results:
        if "error" in result:
            errors += 1
        else:
            counts[result["risk"]] += 1
    payload = {
        "results": results,
        "summary": {
            "checked": sum(counts.values()),
            "skipped": errors,
            "high": counts["high"],
            "medium": counts["medium"],
            "low": counts["low"],
            "none": counts["none"],
        },
    }
    return json.dumps(payload, indent=2, ensure_ascii=True)


def _split_lines(text: str) -> list:
    return [line.strip() for line in text.splitlines() if line.strip()]


def _read_stdin() -> list:
    if sys.stdin is None or sys.stdin.isatty():
        return []
    data = sys.stdin.read(MAX_INPUT_BYTES + 1)
    if len(data) > MAX_INPUT_BYTES:
        raise SystemExit("phishingurl: stdin is larger than 1 MiB - split the list")
    return _split_lines(data)


def _read_file(path: str) -> list:
    """Read the URL list the user named. Read-only, bounded, nothing else."""
    target = pathlib.Path(path)
    try:
        with target.open("rb") as handle:
            data = handle.read(MAX_INPUT_BYTES + 1)
    except OSError as exc:
        raise SystemExit("phishingurl: cannot read {0}: {1}".format(path, exc.strerror or exc))
    if len(data) > MAX_INPUT_BYTES:
        raise SystemExit("phishingurl: {0} is larger than 1 MiB - split the list".format(path))
    return _split_lines(data.decode("utf-8", "replace"))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="phishingurl",
        description="Score a URL for phishing signals, offline, and explain every point.",
        epilog="Exit codes: 0 no URL reached --fail-over, 1 a URL did, 2 bad input.",
    )
    parser.add_argument("urls", nargs="*", metavar="URL", help="URLs to score")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--from-file", metavar="PATH", default=None,
                        help="read one URL per line from this file")
    parser.add_argument("--fail-over", metavar="SCORE", type=int, default=None,
                        help="exit 1 if any URL scores at or above SCORE (0-100)")
    args = parser.parse_args(argv)

    if args.fail_over is not None and not 0 <= args.fail_over <= 100:
        parser.error("--fail-over must be between 0 and 100")

    urls = [url.strip() for url in args.urls if url.strip()]
    if args.from_file is not None:
        urls.extend(_read_file(args.from_file))
    if not urls:
        urls = _read_stdin()
    if not urls:
        print("phishingurl: no URLs given - pass them as arguments, --from-file or on stdin",
              file=sys.stderr)
        return 2
    if len(urls) > MAX_URLS:
        print("phishingurl: more than {0} URLs - split the list".format(MAX_URLS),
              file=sys.stderr)
        return 2

    results = []
    for url in urls:
        try:
            results.append(analyze(url))
        except ValueError as exc:
            results.append({"url": url, "error": str(exc)})

    print(render_json(results) if args.json else render_text(results))

    skipped = sum(1 for result in results if "error" in result)
    if skipped:
        return 2
    if args.fail_over is not None:
        if any(result["score"] >= args.fail_over for result in results):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
