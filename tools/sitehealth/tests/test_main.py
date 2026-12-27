from datetime import datetime, timezone

import sitehealth_main as cli

CERT = {
    "notBefore": "Jan  1 00:00:00 2026 GMT",
    "notAfter": "Dec 31 23:59:59 2027 GMT",
    "subject": ((("commonName", "example.com"),),),
    "issuer": ((("organizationName", "Test CA"),),),
    "subjectAltName": (("DNS", "example.com"),),
}


def fake_fetch(status=200, final=None, headers=None, seconds=0.12):
    def _fetch(url, timeout):
        return status, final or url, headers or {"Server": "nginx", "Content-Type": "text/html"}, seconds

    return _fetch


def test_healthy_site():
    report = cli.inspect("https://example.com", fetcher=fake_fetch(), cert_fetcher=lambda *a: CERT)
    state, problems = cli.verdict(report)
    assert state == "ok"
    assert problems == []
    assert report["server"] == "nginx"
    assert report["tls_issuer"] == "Test CA"


def test_http_error_is_down():
    report = cli.inspect("https://example.com", fetcher=fake_fetch(status=404), cert_fetcher=lambda *a: CERT)
    state, problems = cli.verdict(report)
    assert state == "down"
    assert any("404" in problem for problem in problems)


def test_redirect_is_reported():
    report = cli.inspect(
        "http://example.com",
        fetcher=fake_fetch(final="https://www.example.com/"),
    )
    assert report["redirected"] is True
    assert "www.example.com" in report["final_url"]


def test_plain_http_has_no_tls():
    report = cli.inspect("http://example.com", fetcher=fake_fetch())
    assert report["https"] is False
    assert report["tls_days"] is None


def test_broken_certificate_is_a_finding_not_a_crash():
    def boom(*_args):
        raise OSError("certificate verify failed")

    report = cli.inspect("https://example.com", fetcher=fake_fetch(), cert_fetcher=boom)
    state, problems = cli.verdict(report)
    assert state == "down"
    assert any("TLS" in problem for problem in problems)


def test_short_certificate_lifetime_warns():
    short = dict(CERT, notAfter="Jan  5 00:00:00 2027 GMT")
    report = cli.inspect(
        "https://example.com", fetcher=fake_fetch(), cert_fetcher=lambda *a: short
    )
    _state, problems = cli.verdict(report, warn_days=30)
    assert any("expires" in problem for problem in problems)


def test_bad_url_scheme_is_rejected():
    try:
        cli.inspect("ftp://example.com", fetcher=fake_fetch())
    except ValueError as exc:
        assert "http" in str(exc)
    else:
        raise AssertionError("expected ValueError")


def test_render_shows_the_summary():
    report = cli.inspect("https://example.com", fetcher=fake_fetch(), cert_fetcher=lambda *a: CERT)
    state, problems = cli.verdict(report)
    text = cli.render(report, state, problems)
    assert "OK" in text
    assert "status" in text and "tls" in text


def test_main_returns_one_when_down(monkeypatch, capsys):
    monkeypatch.setattr(cli, "inspect", lambda url, timeout: {
        "url": url, "status": 500, "final_url": url, "redirected": False, "seconds": 0.1,
        "server": "nginx", "content_type": "text/html", "https": True,
        "tls_days": 90, "tls_issuer": "Test CA",
    })
    assert cli.main(["https://example.com"]) == 1
    assert "DOWN" in capsys.readouterr().out


# --- regression test for DT-20261215-047 ------------------------------------

def test_missing_status_is_not_healthy():
    """A response with no status used to be invented as 200 -> 'ok'."""
    report = {"status": None, "tls_days": None, "final_url": "http://x", "url": "http://x"}
    state, problems = cli.verdict(report)
    assert state == "down"
    assert any("no status" in p for p in problems)
