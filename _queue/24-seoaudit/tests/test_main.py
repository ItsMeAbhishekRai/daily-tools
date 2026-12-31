import io
import json
import sys
import types

import pytest

import seoaudit_main as cli

GOOD = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>SEO audit for a small site</title>
<meta name="description" content="A short page that passes every seoaudit check, used as the baseline for the test suite.">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="canonical" href="https://example.com/">
</head>
<body>
<h1>SEO audit</h1>
<h2>What it checks</h2>
<p>Title, description, headings and images.</p>
<img src="hero.png" alt="A screenshot of the audit output">
<a href="/about">About</a>
</body>
</html>
"""


def levels(report, check=None):
    return [item["level"] for item in report["issues"]
            if check is None or item["check"] == check]


def write(tmp_path, name, text):
    target = tmp_path / name
    target.write_text(text, encoding="utf-8")
    return target


def test_good_page_has_no_issues():
    report = cli.analyze(GOOD, len(GOOD))
    assert report["issues"] == []
    assert report["ok"] is True
    assert report["title"] == "SEO audit for a small site"
    assert report["h1_count"] == 1
    assert report["images"] == 1
    assert report["images_missing_alt"] == 0
    assert report["links"] == 1
    assert report["external_links"] == 0
    assert report["canonical"] == "https://example.com/"


def test_missing_title_is_an_error():
    report = cli.analyze("<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'></head><body><h1>x</h1></body></html>")
    assert "error" in levels(report, "title")
    assert report["ok"] is False


def test_short_and_long_title_warn():
    short = "<!DOCTYPE html><html lang='en'><head><title>Hi</title></head><body><h1>x</h1></body></html>"
    long_title = "A" * 70
    long = "<!DOCTYPE html><html lang='en'><head><title>{0}</title></head><body><h1>x</h1></body></html>".format(long_title)
    assert "warning" in levels(cli.analyze(short), "title")
    assert "warning" in levels(cli.analyze(long), "title")
    assert levels(cli.analyze(long), "title") == ["warning"]


def test_title_whitespace_and_entities_are_normalised():
    html = "<!DOCTYPE html><html lang='en'><head><title>  Tom &amp; Jerry\n   rule  </title></head><body><h1>x</h1></body></html>"
    report = cli.analyze(html)
    assert report["title"] == "Tom & Jerry rule"


def test_missing_and_long_description_warn():
    missing = cli.analyze("<!DOCTYPE html><html lang='en'><head><title>Enough of a title here</title></head><body><h1>x</h1></body></html>")
    assert "warning" in levels(missing, "description")
    long_desc = "<!DOCTYPE html><html lang='en'><head><meta name='description' content='{0}'></head><body><h1>x</h1></body></html>".format("d" * 200)
    assert "warning" in levels(cli.analyze(long_desc), "description")


def test_missing_lang_doctype_charset_viewport_warn():
    html = "<html><head><title>Enough of a title here</title></head><body><h1>x</h1></body></html>"
    report = cli.analyze(html)
    for check in ("doctype", "lang", "charset", "viewport"):
        assert "warning" in levels(report, check), check


def test_no_h1_and_multiple_h1_warn():
    none = cli.analyze("<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='x'></head><body><h2>Only h2</h2></body></html>")
    assert "warning" in levels(none, "h1")
    many = cli.analyze("<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='x'></head><body><h1>One</h1><h1>Two</h1></body></html>")
    assert "warning" in levels(many, "h1")
    assert many["h1_count"] == 2


def test_heading_level_jump_warns():
    html = ("<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='x'>"
            "</head><body><h1>Top</h1><h3>Jumped</h3></body></html>")
    report = cli.analyze(html)
    assert "warning" in levels(report, "headings")
    ok = ("<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='x'>"
          "</head><body><h1>Top</h1><h2>Next</h2><h3>Fine</h3></body></html>")
    assert "headings" not in [item["check"] for item in cli.analyze(ok)["issues"]]


def test_images_without_alt_are_counted_but_empty_alt_is_fine():
    html = ("<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='x'>"
            "</head><body><h1>Top</h1>"
            "<img src='a.png'><img src='b.png' alt=''><img src='c.png' alt='Cat'></body></html>")
    report = cli.analyze(html)
    assert report["images"] == 3
    assert report["images_missing_alt"] == 1
    message = [item["message"] for item in report["issues"] if item["check"] == "alt"][0]
    assert "1 of 3 images" in message and "a.png" in message


def test_canonical_missing_is_info_and_present_is_clean():
    missing = cli.analyze("<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='x'></head><body><h1>Top</h1></body></html>")
    assert "info" in levels(missing, "canonical")
    present = cli.analyze("<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='x'><link rel='canonical' href='https://example.com/'></head><body><h1>Top</h1></body></html>")
    assert "canonical" not in [item["check"] for item in present["issues"]]


def test_noindex_is_reported_as_info():
    html = ("<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='x'>"
            "<meta name='robots' content='noindex, nofollow'></head><body><h1>Top</h1></body></html>")
    report = cli.analyze(html)
    assert "info" in levels(report, "robots")


def test_heavy_page_warns_about_size():
    report = cli.analyze(GOOD, cli.HEAVY_BYTES + 10)
    assert "warning" in levels(report, "size")


def test_script_and_style_text_is_not_counted_as_words():
    html = ("<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='x'>"
            "<style>body { color: red; }</style><script>var hidden = 'many words here in script';</script>"
            "</head><body><h1>Top</h1><p>two words</p></body></html>")
    report = cli.analyze(html)
    assert "hidden" not in " ".join(item["message"] for item in report["issues"])
    assert report["scripts"] == 1
    assert report["styles"] == 1
    assert report["words"] < 10


def test_links_are_counted_internal_and_external():
    html = ("<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='x'>"
            "</head><body><h1>Top</h1>"
            "<a href='/a'>a</a><a href='https://other.example/b'>b</a><a href='//cdn.example/c'>c</a>"
            "<a href='mailto:me@example.com'>d</a><a>no href</a></body></html>")
    report = cli.analyze(html)
    assert report["links"] == 4
    assert report["external_links"] == 2


def test_decode_uses_declared_charset_then_utf8():
    assert cli.decode("caf\u00e9".encode("latin-1"), "latin-1") == "caf\u00e9"
    assert cli.decode("caf\u00e9".encode("utf-8")) == "caf\u00e9"
    assert cli.decode(b"\xff\xfe", "no-such-codec") == "\ufffd\ufffd"
    assert cli.decode("caf\u00e9".encode("utf-8"), "bogus") == "caf\u00e9"


def test_fetch_rejects_bad_schemes():
    for url in ("ftp://example.com/x", "file:///etc/passwd", "javascript:alert(1)",
                "example.com/page", "http://"):
        with pytest.raises(cli.FetchError):
            cli.fetch(url)


def test_redirect_to_non_http_scheme_is_refused():
    handler = cli._SafeRedirects()
    with pytest.raises(cli.FetchError):
        handler.redirect_request(None, None, 302, "Found", {}, "ftp://example.com/file")


class FakeResponse:
    def __init__(self, body=b"", url="https://example.com/", charset="utf-8",
                 content_length=None):
        self.body = body
        self.url = url
        self.charset = charset
        self.headers = FakeHeaders(charset, content_length)

    def geturl(self):
        return self.url

    def read(self, limit=-1):
        return self.body[:limit] if limit and limit > 0 else self.body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeHeaders:
    def __init__(self, charset, content_length):
        self._charset = charset
        self._length = content_length

    def get(self, name, default=None):
        if name.lower() == "content-length":
            return self._length if self._length is not None else default
        return default

    def get_content_charset(self):
        return self._charset


def fake_opener(response):
    class Opener:
        def open(self, request, timeout=None):
            return response

    return lambda handler: Opener()


def test_fetch_reads_page_and_reports_charset(monkeypatch):
    monkeypatch.setattr(cli, "build_opener", fake_opener(FakeResponse(b"<html></html>", charset="latin-1")))
    data, charset = cli.fetch("https://example.com/")
    assert data == b"<html></html>"
    assert charset == "latin-1"


def test_fetch_refuses_oversize_content_length(monkeypatch):
    response = FakeResponse(b"x", content_length="99999999")
    monkeypatch.setattr(cli, "build_opener", fake_opener(response))
    with pytest.raises(cli.FetchError) as caught:
        cli.fetch("https://example.com/", max_bytes=1024)
    assert "Content" not in str(caught.value) and "over the" in str(caught.value)


def test_fetch_refuses_body_over_the_limit(monkeypatch):
    response = FakeResponse(b"x" * 2048)
    monkeypatch.setattr(cli, "build_opener", fake_opener(response))
    with pytest.raises(cli.FetchError):
        cli.fetch("https://example.com/", max_bytes=1024)


def test_fetch_refuses_final_url_with_bad_scheme(monkeypatch):
    response = FakeResponse(b"x", url="ftp://example.com/")
    monkeypatch.setattr(cli, "build_opener", fake_opener(response))
    with pytest.raises(cli.FetchError):
        cli.fetch("https://example.com/")


def test_read_document_file_and_limits(tmp_path):
    page = write(tmp_path, "page.html", GOOD)
    data, charset = cli.read_document(str(page))
    assert data == GOOD.encode("utf-8")
    assert charset == ""
    with pytest.raises(cli.FetchError):
        cli.read_document(str(page), max_bytes=10)
    with pytest.raises(cli.FetchError):
        cli.read_document(str(tmp_path / "missing.html"))
    with pytest.raises(cli.FetchError):
        cli.read_document("ftp://example.com/x")


def test_read_document_stdin(monkeypatch):
    fake = types.SimpleNamespace(buffer=io.BytesIO(GOOD.encode("utf-8")))
    monkeypatch.setattr(sys, "stdin", fake)
    data, charset = cli.read_document("-")
    assert data.decode("utf-8") == GOOD


def test_main_clean_page_exits_zero(tmp_path, capsys):
    page = write(tmp_path, "good.html", GOOD)
    assert cli.main([str(page)]) == 0
    out = capsys.readouterr().out
    assert "0 errors, 0 warnings" in out
    assert "title        SEO audit for a small site" in out


def test_main_missing_title_exits_one(tmp_path, capsys):
    page = write(tmp_path, "bad.html", "<html><body><p>nothing here</p></body></html>")
    assert cli.main([str(page)]) == 1
    assert "ERROR" in capsys.readouterr().out


def test_main_strict_fails_on_warnings_only(tmp_path):
    page = write(tmp_path, "warn.html", "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>"
                "<title>Enough of a title here</title><meta name='viewport' content='x'>"
                "<meta name='description' content='A description that is comfortably long enough for the check to pass.'>"
                "<link rel='canonical' href='https://example.com/'></head><body><h1>Top</h1></body></html>")
    assert cli.main([str(page)]) == 0
    assert cli.main([str(page), "--strict"]) == 0
    missing_alt = "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><title>Enough of a title here</title>" \
                  "<meta name='viewport' content='x'><meta name='description' content='" + "d" * 80 + "'>" \
                  "<link rel='canonical' href='https://example.com/'></head><body><h1>Top</h1><img src='a.png'></body></html>"
    page2 = write(tmp_path, "alt.html", missing_alt)
    assert cli.main([str(page2)]) == 0
    assert cli.main([str(page2), "--strict"]) == 1


def test_main_json_output_is_valid_and_bounded(tmp_path, capsys):
    page = write(tmp_path, "good.html", GOOD)
    assert cli.main([str(page), "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert payload["title"] == "SEO audit for a small site"
    assert payload["errors"] == 0
    assert payload["headings"][0] == {"level": 1, "text": "SEO audit"}


def test_main_unreadable_input_exits_two(tmp_path, capsys):
    assert cli.main([str(tmp_path / "nope.html")]) == 2
    assert "seoaudit:" in capsys.readouterr().err


def test_main_rejects_nonsense_limits(tmp_path):
    page = write(tmp_path, "good.html", GOOD)
    for argv in ([str(page), "--max-bytes", "0"],
                 [str(page), "--timeout", "0"],
                 [str(page), "--max-issues", "-1"]):
        with pytest.raises(SystemExit) as caught:
            cli.main(argv)
        assert caught.value.code == 2


def test_main_max_issues_truncates_the_list(tmp_path, capsys):
    page = write(tmp_path, "empty.html", "<html><body></body></html>")
    assert cli.main([str(page), "--max-issues", "1"]) == 1
    out = capsys.readouterr().out
    assert "more (raise --max-issues to see them)" in out
    assert out.count("WARNING") + out.count("ERROR") + out.count("INFO") == 1


def test_render_reports_canonical_and_counts():
    report = cli.analyze(GOOD, len(GOOD))
    report["source"] = "page.html"
    text = cli.render(report)
    assert "canonical    https://example.com/" in text
    assert "0 errors, 0 warnings, 0 info" in text


def test_version_flag(capsys):
    with pytest.raises(SystemExit) as caught:
        cli.main(["--version"])
    assert caught.value.code == 0
    assert "seoaudit" in capsys.readouterr().out
