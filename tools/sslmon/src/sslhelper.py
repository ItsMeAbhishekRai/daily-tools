"""Shared certificate reading for sslmon and sitehealth."""
from __future__ import annotations

import socket
import ssl
from datetime import datetime, timezone

DATE_FORMAT = "%b %d %H:%M:%S %Y %Z"


def parse_cert_time(value: str) -> datetime:
    """Parse the date format certificates use, e.g. 'Jun  1 12:00:00 2027 GMT'."""
    cleaned = " ".join(value.split())
    return datetime.strptime(cleaned, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)


def fetch_cert(host: str, port: int = 443, timeout: float = 10.0) -> dict:
    """Read the certificate a host presents. Raises OSError or ssl.SSLError on failure."""
    context = ssl.create_default_context()
    with socket.create_connection((host, port), timeout=timeout) as raw:
        with context.wrap_socket(raw, server_hostname=host) as tls:
            cert = tls.getpeercert() or {}
    return cert


def summarise(cert: dict, now: datetime = None) -> dict:
    """Turn a certificate dict into the facts worth printing."""
    now = now or datetime.now(timezone.utc)
    not_after = parse_cert_time(cert["notAfter"])
    not_before = parse_cert_time(cert["notBefore"])
    days_left = (not_after - now).days
    subject = dict(item[0] for item in cert.get("subject", ()) if item)
    issuer = dict(item[0] for item in cert.get("issuer", ()) if item)
    names = [value for kind, value in cert.get("subjectAltName", ()) if kind == "DNS"]
    return {
        "subject": subject.get("commonName", "?"),
        "issuer": issuer.get("organizationName", issuer.get("commonName", "?")),
        "not_before": not_before.date().isoformat(),
        "not_after": not_after.date().isoformat(),
        "days_left": days_left,
        "expired": days_left < 0,
        "names": names,
    }
