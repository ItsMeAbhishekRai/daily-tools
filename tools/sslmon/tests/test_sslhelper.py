from datetime import datetime, timezone

import sslhelper


def test_parse_cert_time_handles_double_spaces():
    parsed = sslhelper.parse_cert_time("Jun  1 12:00:00 2027 GMT")
    assert parsed.year == 2027
    assert parsed.month == 6
    assert parsed.day == 1


def test_summarise_reports_the_dates():
    cert = {
        "notBefore": "Jan  1 00:00:00 2026 GMT",
        "notAfter": "Jan  1 00:00:00 2027 GMT",
        "subject": ((("commonName", "example.com"),),),
        "issuer": ((("organizationName", "Test CA"),),),
        "subjectAltName": (("DNS", "example.com"), ("DNS", "www.example.com")),
    }
    result = sslhelper.summarise(cert, now=datetime(2026, 12, 1, tzinfo=timezone.utc))
    assert result["subject"] == "example.com"
    assert result["issuer"] == "Test CA"
    assert result["days_left"] == 31
    assert result["expired"] is False
    assert result["names"] == ["example.com", "www.example.com"]


def test_summarise_marks_an_expired_certificate():
    cert = {
        "notBefore": "Jan  1 00:00:00 2024 GMT",
        "notAfter": "Jan  1 00:00:00 2025 GMT",
        "subject": ((("commonName", "old.example"),),),
        "issuer": ((("organizationName", "Test CA"),),),
    }
    result = sslhelper.summarise(cert, now=datetime(2026, 1, 1, tzinfo=timezone.utc))
    assert result["expired"] is True
    assert result["days_left"] < 0
