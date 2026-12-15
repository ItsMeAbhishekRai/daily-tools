from datetime import datetime, timezone

import sslmon_main as cli
import sslhelper

CERT = {
    "notBefore": "Jan  1 00:00:00 2026 GMT",
    "notAfter": "Dec 31 23:59:59 2026 GMT",
    "subject": ((("commonName", "example.com"),),),
    "issuer": ((("organizationName", "Test CA"),),),
    "subjectAltName": (("DNS", "example.com"),),
}


def test_render_shows_the_dates_and_status():
    summary = sslhelper.summarise(CERT, now=datetime(2026, 1, 2, tzinfo=timezone.utc))
    text = cli.render("example.com", 443, summary, warn=14)
    assert "example.com:443" in text
    assert "Test CA" in text
    assert "STATUS    ok" in text


def test_render_warns_when_close_to_expiry():
    summary = sslhelper.summarise(CERT, now=datetime(2026, 12, 25, tzinfo=timezone.utc))
    text = cli.render("example.com", 443, summary, warn=14)
    assert "expiring soon" in text


def test_render_marks_an_expired_certificate():
    summary = sslhelper.summarise(CERT, now=datetime(2027, 1, 5, tzinfo=timezone.utc))
    text = cli.render("example.com", 443, summary, warn=14)
    assert "EXPIRED" in text


def test_names_are_listed():
    summary = sslhelper.summarise(CERT, now=datetime(2026, 1, 2, tzinfo=timezone.utc))
    assert "example.com" in cli.render("example.com", 443, summary, warn=14)


def test_main_reports_a_connection_failure(monkeypatch, capsys):
    def boom(*_args, **_kwargs):
        raise OSError("connection refused")

    monkeypatch.setattr(cli.sslhelper, "fetch_cert", boom)
    assert cli.main(["nohost.example"]) == 2
    assert "connection refused" in capsys.readouterr().err


def test_main_exit_code_when_expiring(monkeypatch, capsys):
    monkeypatch.setattr(cli.sslhelper, "fetch_cert", lambda *a, **k: CERT)
    monkeypatch.setattr(cli, "datetime", type("D", (), {"now": staticmethod(lambda tz=None: datetime(2026, 12, 25, tzinfo=timezone.utc))}))
    assert cli.main(["example.com"]) == 1


def test_main_reports_a_missing_certificate_file(capsys):
    assert cli.main(["--file", "/nope/cert.pem"]) == 2
    assert "sslmon:" in capsys.readouterr().err


def test_main_without_arguments_is_an_error(capsys):
    assert cli.main([]) == 2
