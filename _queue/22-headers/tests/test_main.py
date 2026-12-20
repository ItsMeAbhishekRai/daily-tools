"""Tests for headers - parsing, scoring, cookies, bounds and the network path."""
from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

import headers_main as H

CLEAN = (
    "HTTP/2 200 \n"
    "content-type: text/html; charset=utf-8\n"
    "strict-transport-security: max-age=31536000; includeSubDomains; preload\n"
    "content-security-policy: default-src 'self'; script-src 'self'; object-src 'none'; "
    "frame-ancestors 'none'; upgrade-insecure-requests\n"
    "x-content-type-options: nosniff\n"
    "x-frame-options: DENY\n"
    "referrer-policy: strict-origin-when-cross-origin\n"
    "permissions-policy: camera=(), microphone=(), geolocation=()\n"
    "cross-origin-opener-policy: same-origin\n"
    "cross-origin-resource-policy: same-origin\n"
    "set-cookie: session=SECRETVALUE; Path=/; Secure; HttpOnly; SameSite=Lax\n"
)

BARE = "HTTP/1.1 200 OK\ncontent-type: text/html\n"


def parse(text: str) -> H.Response:
    return H.parse_headers(text, "fixture")


def scored(text: str) -> dict:
    return H.audit(parse(text))


def level_of(report: dict, check_id: str) -> str:
    for check in report["checks"]:
        if check["id"] == check_id:
            return check["level"]
    raise AssertionError("{0} not in report".format(check_id))


def texts(report: dict, check_id: str) -> str:
    for check in report["checks"]:
        if check["id"] == check_id:
            return " | ".join(finding["text"] for finding in check["findings"])
    raise AssertionError("{0} not in report".format(check_id))


# --- parsing -------------------------------------------------------------


def test_parse_single_block_reads_status_and_headers():
    response = parse(CLEAN)
    assert response.status == 200
    assert response.get("x-content-type-options") == "nosniff"
    assert response.get("X-Content-Type-Options") == "nosniff"
    assert response.redirects == 0


def test_parse_redirect_chain_counts_redirects_and_keeps_the_last_block():
    text = (
        "HTTP/1.1 301 Moved Permanently\nlocation: https://example.com/\nserver: old/1.0\n"
        "\n"
        "HTTP/2 200 OK\nx-content-type-options: nosniff\n"
    )
    response = parse(text)
    assert response.status == 200
    assert response.redirects == 1
    assert response.get("location") is None
    assert response.get("server") is None


def test_parse_block_without_a_status_line():
    response = parse("x-frame-options: DENY\nreferrer-policy: no-referrer\n")
    assert response.status is None
    assert response.get("x-frame-options") == "DENY"


def test_parse_folded_header_is_joined():
    response = parse("HTTP/1.1 200 OK\ncontent-security-policy: default-src 'self';\n  img-src *\n")
    assert response.get("content-security-policy") == "default-src 'self'; img-src *"


def test_parse_stops_at_a_body():
    response = parse("HTTP/1.1 200 OK\nx-content-type-options: nosniff\n\n<html>not: a header</html>\n")
    assert response.get("not") is None
    assert len(response.headers) == 1


def test_parse_skips_a_line_that_is_not_a_header():
    response = parse("HTTP/1.1 200 OK\nthis line has no colon\nx-frame-options: DENY\n")
    assert response.get("x-frame-options") == "DENY"
    assert len(response.headers) == 1


def test_parse_skips_an_invalid_header_name():
    response = parse("HTTP/1.1 200 OK\nbad name: value\nx-frame-options: DENY\n")
    assert len(response.headers) == 1


def test_parse_keeps_every_set_cookie():
    response = parse("HTTP/1.1 200 OK\nset-cookie: a=1; Secure\nset-cookie: b=2; Secure\n")
    assert len(response.get_all("set-cookie")) == 2


def test_parse_empty_input_raises():
    with pytest.raises(H.InputError):
        parse("\n\n\n")


# --- scoring -------------------------------------------------------------


def test_a_clean_response_scores_100_and_grade_a():
    report = scored(CLEAN)
    assert report["score"] == 100
    assert report["grade"] == "A"
    assert report["counts"]["error"] == 0
    assert report["counts"]["warning"] == 0


def test_no_set_cookie_removes_the_weight_instead_of_scoring_it():
    report = scored(CLEAN.replace("set-cookie: session=SECRETVALUE; Path=/; Secure; "
                                 "HttpOnly; SameSite=Lax\n", ""))
    assert report["score"] == 100
    assert report["applicable_weight"] == 88
    cookie = [check for check in report["checks"] if check["id"] == "cookies"][0]
    assert cookie["applicable"] is False


def test_a_bare_response_scores_low_and_grade_f():
    report = scored(BARE)
    assert report["score"] < 60
    assert report["grade"] == "F"
    assert report["counts"]["error"] >= 4


def test_hsts_is_not_applicable_over_plain_http():
    http_response = H.Response(
        source="http://example.com", scheme="http", status=200, reason="OK", headers=[]
    )
    check = H.check_hsts(http_response)
    assert check.applicable is False
    assert check.level == "info"


def test_hsts_short_max_age_warns():
    report = scored(CLEAN.replace("max-age=31536000; includeSubDomains; preload", "max-age=600"))
    assert level_of(report, "strict-transport-security") == "warning"
    assert "180-day minimum" in texts(report, "strict-transport-security")


def test_hsts_max_age_zero_is_an_error():
    report = scored(CLEAN.replace("max-age=31536000; includeSubDomains; preload", "max-age=0"))
    assert level_of(report, "strict-transport-security") == "error"


def test_hsts_without_max_age_is_an_error():
    report = scored(CLEAN.replace(
        "strict-transport-security: max-age=31536000; includeSubDomains; preload",
        "strict-transport-security: includeSubDomains"))
    assert level_of(report, "strict-transport-security") == "error"


def test_report_only_csp_is_an_error():
    report = scored(CLEAN.replace(
        "content-security-policy: default-src 'self'; script-src 'self'; object-src 'none'; "
        "frame-ancestors 'none'; upgrade-insecure-requests\n",
        "content-security-policy-report-only: default-src 'self'\n"))
    assert level_of(report, "content-security-policy") == "error"
    assert "Report-Only" in texts(report, "content-security-policy")


def test_csp_unsafe_inline_warns():
    report = scored(CLEAN.replace("script-src 'self'", "script-src 'self' 'unsafe-inline'"))
    assert level_of(report, "content-security-policy") == "warning"
    assert "unsafe-inline" in texts(report, "content-security-policy")


def test_csp_wildcard_script_source_warns():
    report = scored(CLEAN.replace("script-src 'self'", "script-src *"))
    assert "allows '*'" in texts(report, "content-security-policy")


def test_nosniff_is_required():
    report = scored(CLEAN.replace("x-content-type-options: nosniff\n", ""))
    assert level_of(report, "x-content-type-options") == "error"


def test_wrong_nosniff_value_warns():
    report = scored(CLEAN.replace("x-content-type-options: nosniff", "x-content-type-options: true"))
    assert level_of(report, "x-content-type-options") == "warning"


def test_frame_ancestors_alone_is_enough():
    report = scored(CLEAN.replace("x-frame-options: DENY\n", ""))
    assert level_of(report, "frame-ancestors") == "pass"


def test_allow_from_warns():
    report = scored(CLEAN.replace("frame-ancestors 'none'; ", "")
                    .replace("x-frame-options: DENY", "x-frame-options: ALLOW-FROM https://a.example"))
    assert level_of(report, "frame-ancestors") == "warning"
    assert "ALLOW-FROM" in texts(report, "frame-ancestors")


def test_no_framing_protection_is_an_error():
    report = scored(CLEAN.replace("frame-ancestors 'none'; ", "").replace("x-frame-options: DENY\n", ""))
    assert level_of(report, "frame-ancestors") == "error"


def test_referrer_unsafe_url_is_an_error():
    report = scored(CLEAN.replace("referrer-policy: strict-origin-when-cross-origin",
                                 "referrer-policy: unsafe-url"))
    assert level_of(report, "referrer-policy") == "error"


def test_referrer_weak_value_warns():
    report = scored(CLEAN.replace("referrer-policy: strict-origin-when-cross-origin",
                                 "referrer-policy: origin"))
    assert level_of(report, "referrer-policy") == "warning"


def test_referrer_fallback_list_uses_the_last_value():
    report = scored(CLEAN.replace("referrer-policy: strict-origin-when-cross-origin",
                                 "referrer-policy: no-referrer, strict-origin-when-cross-origin"))
    assert level_of(report, "referrer-policy") == "pass"


def test_permissions_policy_open_to_every_origin_warns():
    report = scored(CLEAN.replace("permissions-policy: camera=(), microphone=(), geolocation=()",
                                 "permissions-policy: camera=*"))
    assert level_of(report, "permissions-policy") == "warning"
    assert "camera" in texts(report, "permissions-policy")


def test_server_version_banner_warns():
    report = scored(CLEAN + "server: nginx/1.18.0\nx-powered-by: PHP/7.4.33\n")
    assert level_of(report, "information-disclosure") == "warning"
    assert "nginx/1.18.0" in texts(report, "information-disclosure")


def test_xss_filter_mode_block_warns():
    report = scored(CLEAN + "x-xss-protection: 1; mode=block\n")
    assert level_of(report, "x-xss-protection") == "warning"


def test_xss_filter_zero_passes():
    report = scored(CLEAN + "x-xss-protection: 0\n")
    assert level_of(report, "x-xss-protection") == "pass"


# --- cookies -------------------------------------------------------------


def test_cookie_without_secure_is_an_error_on_https():
    report = scored(CLEAN.replace("Path=/; Secure; HttpOnly; SameSite=Lax", "Path=/; HttpOnly"))
    assert level_of(report, "cookies") == "error"


def test_cookie_without_httponly_warns():
    report = scored(CLEAN.replace("; HttpOnly", ""))
    assert "no HttpOnly" in texts(report, "cookies")


def test_cookie_samesite_none_without_secure_is_an_error():
    report = scored(CLEAN.replace("; Secure; HttpOnly; SameSite=Lax", "; SameSite=None"))
    assert level_of(report, "cookies") == "error"
    assert "SameSite=None without Secure" in texts(report, "cookies")


def test_cookie_without_samesite_warns():
    report = scored(CLEAN.replace("; SameSite=Lax", ""))
    assert "no SameSite" in texts(report, "cookies")


def test_cookie_values_never_appear_in_the_report():
    report = scored(CLEAN)
    rendered = H.render_text(report, 80) + json.dumps(report)
    assert "SECRETVALUE" not in rendered


# --- hostile input -------------------------------------------------------


def test_control_characters_are_stripped_before_printing():
    report = scored("HTTP/1.1 200 OK\nserver: nginx\x1b[2J\x1b[31m/1.18.0\n")
    rendered = H.render_text(report, 80) + json.dumps(report)
    assert "\x1b" not in rendered
    assert "1.18.0" in rendered


def test_a_very_long_header_value_is_capped():
    report = scored("HTTP/1.1 200 OK\nx-powered-by: " + "A" * 5000 + "\n")
    rendered = json.dumps(report)
    assert len(rendered) < 4000
    assert "AAA..." in rendered


def test_a_status_reason_with_control_characters_is_stripped():
    response = parse("HTTP/1.1 200 \x1b[31mOK\x1b[0m\nx-frame-options: DENY\n")
    assert "\x1b" not in response.reason


# --- rendering and exit codes -------------------------------------------


def test_render_text_shows_the_score_and_the_grade():
    rendered = H.render_text(scored(BARE), 80)
    assert "score" in rendered and "grade F" in rendered
    assert "below target" in rendered


def test_main_returns_0_when_the_score_meets_the_target(tmp_path, capsys):
    target = tmp_path / "clean.txt"
    target.write_text(CLEAN, encoding="utf-8")
    assert H.main([str(target)]) == 0
    assert "grade A" in capsys.readouterr().out


def test_main_returns_1_below_the_target(tmp_path, capsys):
    target = tmp_path / "bare.txt"
    target.write_text(BARE, encoding="utf-8")
    assert H.main([str(target)]) == 1
    assert "below target" in capsys.readouterr().out


def test_main_returns_0_when_the_target_is_lowered(tmp_path):
    target = tmp_path / "bare.txt"
    target.write_text(BARE, encoding="utf-8")
    assert H.main([str(target), "--fail-under", "0"]) == 0


def test_json_output_has_the_expected_shape(tmp_path, capsys):
    target = tmp_path / "clean.txt"
    target.write_text(CLEAN, encoding="utf-8")
    H.main([str(target), "--json"])
    report = json.loads(capsys.readouterr().out)
    assert set(["source", "score", "grade", "checks", "counts", "passes"]) <= set(report)
    assert isinstance(report["checks"], list) and len(report["checks"]) == 11
    assert report["passes"] is True


def test_main_returns_2_for_a_missing_file(capsys):
    assert H.main(["/nonexistent/headers.txt"]) == 2
    assert "cannot read" in capsys.readouterr().err


def test_main_returns_2_for_an_oversized_input(tmp_path, capsys):
    target = tmp_path / "huge.txt"
    target.write_bytes(b"x-frame-options: DENY\n" + b"a" * (H.MAX_INPUT_BYTES + 10))
    assert H.main([str(target)]) == 2
    assert "larger than" in capsys.readouterr().err


def test_main_returns_2_for_empty_input(tmp_path, capsys):
    target = tmp_path / "empty.txt"
    target.write_text("\n\n", encoding="utf-8")
    assert H.main([str(target)]) == 2
    assert "empty" in capsys.readouterr().err


@pytest.mark.parametrize("bad", ["101", "-1"])
def test_main_rejects_an_out_of_range_fail_under(bad, capsys):
    assert H.main(["clean.txt", "--fail-under", bad]) == 2
    assert "--fail-under" in capsys.readouterr().err


def test_main_rejects_an_out_of_range_timeout(capsys):
    assert H.main(["https://example.com", "--timeout", "0"]) == 2
    assert "--timeout" in capsys.readouterr().err


def test_main_rejects_too_many_redirects(capsys):
    assert H.main(["https://example.com", "--max-redirects", "99"]) == 2
    assert "--max-redirects" in capsys.readouterr().err


# --- URL validation -----------------------------------------------------


@pytest.mark.parametrize("url", [
    "file:///etc/passwd",
    "ftp://example.com/",
    "gopher://example.com/",
    "https:///nohost",
    "https://user:pass@example.com/",
])
def test_check_url_refuses_what_it_should(url):
    with pytest.raises(H.InputError):
        H.check_url(url)


def test_check_url_accepts_http_and_https():
    H.check_url("https://example.com/")
    H.check_url("http://127.0.0.1:8000/")


# --- the network path, against a local server ---------------------------


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802 - the name is fixed by BaseHTTPRequestHandler
        if self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", "/clean")
            self.end_headers()
            return
        if self.path == "/offsite":
            self.send_response(302)
            self.send_header("Location", "file:///etc/passwd")
            self.end_headers()
            return
        if self.path == "/missing":
            self.send_response(404)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Set-Cookie", "session=SECRETVALUE; Secure; HttpOnly; SameSite=Lax")
        self.end_headers()
        self.wfile.write(b"<html>body</html>")

    def log_message(self, *args):
        pass


@pytest.fixture()
def server(monkeypatch):
    for name in ("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY", "all_proxy", "ALL_PROXY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield "http://127.0.0.1:{0}".format(httpd.server_address[1])
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_fetch_reads_headers_from_a_live_server(server):
    response = H.fetch(server + "/clean", timeout=5)
    assert response.status == 200
    assert response.scheme == "http"
    assert response.get("x-content-type-options") == "nosniff"
    assert response.fetched is True


def test_fetch_follows_a_same_host_redirect(server):
    response = H.fetch(server + "/redirect", timeout=5)
    assert response.status == 200
    assert response.redirects == 1


def test_fetch_refuses_a_redirect_to_another_scheme(server):
    with pytest.raises(H.InputError):
        H.fetch(server + "/offsite", timeout=5)


def test_fetch_reports_an_unreachable_host():
    with pytest.raises(H.InputError):
        H.fetch("http://127.0.0.1:1/", timeout=2)


def test_fetch_still_audits_a_404(server):
    response = H.fetch(server + "/missing", timeout=5)
    assert response.status == 404
    assert response.get("x-content-type-options") == "nosniff"


def test_fetched_http_response_skips_hsts(server):
    report = H.audit(H.fetch(server + "/clean", timeout=5))
    hsts = [check for check in report["checks"] if check["id"] == "strict-transport-security"][0]
    assert hsts["applicable"] is False
