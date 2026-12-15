"""Compatibility shim.

The real module is ``sitehealth_main``, which is what gets installed and what gives
this tool a unique import name (DT-20261215-054). ``python src/main.py`` and
``python -m main`` keep working exactly as before.
"""
from __future__ import annotations

import sys

from sitehealth_main import *  # noqa: F401,F403
from sitehealth_main import main  # noqa: F401

USER_AGENT = "sitehealth/0.1 (+https://github.com/ItsMeAbhishekRai/daily-tools)"


def fetch(url: str, timeout: float = 10.0):
    """GET a URL and return (status, final_url, headers, seconds)."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    started = time.time()
    try:
        response = urllib.request.urlopen(request, timeout=timeout)
    except urllib.error.HTTPError as exc:
        return exc.code, url, dict(exc.headers or {}), round(time.time() - started, 3)
    # DT-20261215-047: a missing status used to be invented as 200, so a check
    # that could not tell reported "ok".
    status = getattr(response, "status", None)
    final = response.geturl()
    headers = dict(response.headers or {})
    seconds = round(time.time() - started, 3)
    try:
        response.close()
    except Exception:  # pragma: no cover
        pass
    return status, final, headers, seconds


def inspect(url: str, timeout: float = 10.0, fetcher=None, cert_fetcher=None) -> dict:
    """Everything the report needs, with the network calls injectable for tests."""
    fetcher = fetcher or fetch
    cert_fetcher = cert_fetcher or sslhelper.fetch_cert
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError("give a URL starting with http:// or https://")

    status, final, headers, seconds = fetcher(url, timeout)
    report = {
        "url": url,
        "status": status,
        "final_url": final,
        "redirected": final.rstrip("/") != url.rstrip("/"),
        "seconds": seconds,
        "server": headers.get("Server", "?"),
        "content_type": headers.get("Content-Type", "?"),
        "https": parsed.scheme == "https",
        "tls_days": None,
        "tls_issuer": None,
    }

    if report["https"]:
        host = parsed.hostname
        port = parsed.port or 443
        try:
            summary = sslhelper.summarise(cert_fetcher(host, port), datetime.now(timezone.utc))
            report["tls_days"] = summary["days_left"]
            report["tls_issuer"] = summary["issuer"]
        except Exception as exc:  # a broken certificate is a finding, not a crash
            report["tls_error"] = str(exc)
    return report


def verdict(report: dict, warn_days: int = 14) -> tuple:
    problems = []
    if report["status"] is None:
        problems.append("no status in the response")
    elif not 200 <= report["status"] < 400:
        problems.append("status {0}".format(report["status"]))
    if report.get("tls_error"):
        problems.append("TLS error: " + report["tls_error"])
    if report["tls_days"] is not None and report["tls_days"] <= warn_days:
        problems.append("certificate expires in {0} days".format(report["tls_days"]))
    return ("down" if problems else "ok"), problems


def render(report: dict, state: str, problems, warn_days: int = 14) -> str:
    lines = [
        "{0}  [{1}]".format(report["url"], state.upper()),
        "  status    {0} in {1}s".format(report["status"], report["seconds"]),
    ]
    if report["redirected"]:
        lines.append("  redirect  {0}".format(report["final_url"]))
    lines.append("  server    {0}".format(report["server"]))
    if report["https"]:
        if report["tls_days"] is not None:
            lines.append(
                "  tls       {0} day(s) left, issued by {1}".format(
                    report["tls_days"], report["tls_issuer"]
                )
            )
        elif report.get("tls_error"):
            lines.append("  tls       {0}".format(report["tls_error"]))
    else:
        lines.append("  tls       not used (plain http)")
    if problems:
        lines.append("  problems  " + "; ".join(problems))
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="sitehealth",
        description="Status, redirect, response time and certificate health for a URL, in one screen.",
    )
    parser.add_argument("url", help="URL to check")
    parser.add_argument("-t", "--timeout", type=float, default=10.0, help="seconds per request")
    parser.add_argument("-w", "--warn", type=int, default=14, help="warn when the certificate has fewer days left")
    parser.add_argument("--json", action="store_true", help="print JSON")
    parser.add_argument("--version", action="version", version="sitehealth 0.1.0")
    args = parser.parse_args(argv)

    try:
        report = inspect(args.url, args.timeout)
    except (ValueError, OSError, ssl.SSLError) as exc:
        print("sitehealth: {0}".format(exc), file=sys.stderr)
        return 2

    state, problems = verdict(report, args.warn)
    if args.json:
        import json

        print(json.dumps(dict(report, state=state, problems=problems), indent=2))
    else:
        print(render(report, state, problems, args.warn))
    return 0 if state == "ok" else 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
