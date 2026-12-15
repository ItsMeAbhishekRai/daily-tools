import urllib.error

import urlcheck_main as cli


class FakeResponse:
    def __init__(self, status):
        self.status = status
        self.closed = False

    def close(self):
        self.closed = True


def test_check_success():
    response = FakeResponse(200)
    ok, status, seconds, error = cli.check("https://example.com", opener=lambda *a, **k: response)
    assert ok is True
    assert status == 200
    assert error is None
    assert seconds >= 0
    assert response.closed is True


def test_check_redirect_counts_as_ok():
    ok, status, _seconds, _error = cli.check("http://x", opener=lambda *a, **k: FakeResponse(301))
    assert ok is True and status == 301


def test_check_http_error_is_a_failure_with_a_status():
    def boom(*_args, **_kwargs):
        raise urllib.error.HTTPError("http://x", 404, "Not Found", {}, None)

    ok, status, _seconds, error = cli.check("http://x", opener=boom)
    assert ok is False
    assert status == 404
    assert error is None


def test_check_connection_error():
    def boom(*_args, **_kwargs):
        raise urllib.error.URLError("name resolution failed")

    ok, status, _seconds, error = cli.check("http://x", opener=boom)
    assert ok is False
    assert status is None
    assert "name resolution failed" in error


def test_read_urls_from_args_and_file(tmp_path):
    listing = tmp_path / "urls.txt"
    listing.write_text("https://b.example\n# a comment\n\nhttps://c.example\n")
    urls = cli.read_urls(["https://a.example"], str(listing))
    assert urls == ["https://a.example", "https://b.example", "https://c.example"]


def test_render_marks_failures():
    text = cli.render(
        [
            {"url": "https://ok.example", "ok": True, "status": 200, "seconds": 0.1, "error": None},
            {"url": "https://down.example", "ok": False, "status": None, "seconds": 0.2, "error": "refused"},
        ]
    )
    assert "OK" in text and "FAIL" in text
    assert "refused" in text


def test_main_without_urls_is_an_error(capsys):
    assert cli.main([]) == 2


def test_main_reports_failures_with_exit_code(monkeypatch, capsys):
    monkeypatch.setattr(cli, "check", lambda url, timeout: ("good" in url, 200 if "good" in url else 500, 0.01, None))
    assert cli.main(["https://good.example"]) == 0
    assert cli.main(["https://good.example", "https://bad.example"]) == 1
    assert "2 checked, 1 failed" in capsys.readouterr().out
