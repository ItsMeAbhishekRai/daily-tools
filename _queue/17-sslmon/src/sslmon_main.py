"""sslmon - certificate expiry, issuer and names for a host, with a warning threshold."""
from __future__ import annotations

import argparse
import ssl
import sys
from datetime import datetime, timezone

import sslhelper


def load_cert_file(path: str) -> dict:
    """Read a PEM certificate from disk, in the same shape getpeercert() returns."""
    try:
        return ssl._ssl._test_decode_cert(path)
    except (AttributeError, ssl.SSLError, OSError, ValueError) as exc:
        raise ValueError("cannot read a certificate from {0}: {1}".format(path, exc))


def render(host: str, port: int, summary: dict, warn: int) -> str:
    lines = [
        "{0}:{1}".format(host, port),
        "  subject   {0}".format(summary["subject"]),
        "  issuer    {0}".format(summary["issuer"]),
        "  valid     {0} to {1}".format(summary["not_before"], summary["not_after"]),
        "  expires   in {0} day(s)".format(summary["days_left"]),
    ]
    if summary["names"]:
        lines.append("  names     {0}".format(", ".join(summary["names"][:6])))
    if summary["expired"]:
        lines.append("  STATUS    EXPIRED")
    elif summary["days_left"] <= warn:
        lines.append("  STATUS    expiring soon (warning threshold {0} days)".format(warn))
    else:
        lines.append("  STATUS    ok")
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="sslmon",
        description="Check a TLS certificate: who issued it, when it expires, and which names it covers.",
    )
    parser.add_argument("host", nargs="?", help="hostname, e.g. github.com")
    parser.add_argument("-f", "--file", help="read a PEM certificate from a file instead of connecting")
    parser.add_argument("-p", "--port", type=int, default=443, help="port (default: 443)")
    parser.add_argument("-w", "--warn", type=int, default=14, help="warn when fewer than this many days are left")
    parser.add_argument("--json", action="store_true", help="print JSON")
    parser.add_argument("--version", action="version", version="sslmon 0.1.0")
    args = parser.parse_args(argv)

    if not args.host and not args.file:
        print("sslmon: give a host, or use --file for a saved certificate", file=sys.stderr)
        return 2

    try:
        if args.file:
            cert = load_cert_file(args.file)
        else:
            cert = sslhelper.fetch_cert(args.host, args.port)
        summary = sslhelper.summarise(cert, datetime.now(timezone.utc))
    except Exception as exc:  # network and TLS failures are all reportable
        print("sslmon: {0}: {1}".format(args.host or args.file, exc), file=sys.stderr)
        return 2

    if args.json:
        import json

        print(json.dumps(dict(summary, host=args.host or args.file, port=args.port), indent=2))
    else:
        print(render(args.host or args.file, args.port, summary, args.warn))

    if summary["expired"] or summary["days_left"] <= args.warn:
        return 1
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
