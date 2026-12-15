"""urlcheck - check a list of URLs, with a useful exit code.

Useful in a cron job or a CI step: give it the URLs you care about, get a table
back, and get a non-zero exit when something is down.
"""
from __future__ import annotations

import argparse
import sys
import time
import urllib.error
import urllib.request

USER_AGENT = "urlcheck/0.1 (+https://github.com/ItsMeAbhishekRai/daily-tools)"


def check(url: str, timeout: float = 10.0, opener=None):
    """Return (ok, status, seconds, error) for one URL."""
    if opener is None:
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        opener = urllib.request.urlopen
    else:
        request = url
    started = time.time()
    try:
        response = opener(request, timeout=timeout)
    except urllib.error.HTTPError as exc:  # a real response, just not a happy one
        return (False, exc.code, round(time.time() - started, 3), None)
    except (urllib.error.URLError, ValueError, OSError) as exc:
        reason = getattr(exc, "reason", exc)
        return (False, None, round(time.time() - started, 3), str(reason))

    # DT-20261215-035: both attributes can exist and be None (file:// and data:
    # responses), which used to reach int(None) and crash the whole run.
    status = getattr(response, "status", None)
    if status is None:
        status = getattr(response, "code", None)
    try:
        response.close()
    except Exception:  # pragma: no cover - closing must never break a check
        pass
    if status is None:
        return (False, None, round(time.time() - started, 3), "no status in the response")
    return (200 <= int(status) < 400, int(status), round(time.time() - started, 3), None)


def read_urls(args, filename):
    urls = list(args)
    if filename:
        with open(filename, "r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if line and not line.startswith("#"):
                    urls.append(line)
    return urls


def render(results) -> str:
    width = max([len(item["url"]) for item in results] or [10])
    lines = []
    for item in results:
        status = str(item["status"]) if item["status"] is not None else "---"
        mark = "OK  " if item["ok"] else "FAIL"
        lines.append(
            "{0} {1:>3}  {2:>6.3f}s  {3:<{4}}".format(
                mark, status, item["seconds"], item["url"], width
            )
            + ("  " + item["error"] if item["error"] else "")
        )
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="urlcheck",
        description="Check URLs and report status codes and response times.",
    )
    parser.add_argument("urls", nargs="*", help="URLs to check")
    parser.add_argument("-f", "--file", help="file with one URL per line")
    parser.add_argument("-t", "--timeout", type=float, default=10.0, help="seconds per request")
    parser.add_argument("--json", action="store_true", help="print JSON")
    parser.add_argument("--version", action="version", version="urlcheck 0.1.0")
    args = parser.parse_args(argv)

    try:
        urls = read_urls(args.urls, args.file)
    except OSError as exc:
        print("urlcheck: {0}".format(exc), file=sys.stderr)
        return 2
    if not urls:
        print("urlcheck: give me at least one URL, or use --file", file=sys.stderr)
        return 2

    results = []
    for url in urls:
        ok, status, seconds, error = check(url, args.timeout)
        results.append({"url": url, "ok": ok, "status": status, "seconds": seconds, "error": error})

    if args.json:
        import json

        print(json.dumps(results, indent=2))
    else:
        print(render(results))

    failures = sum(1 for item in results if not item["ok"])
    if not args.json:
        print("\n{0} checked, {1} failed".format(len(results), failures))
    return 1 if failures else 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
