"""Tests for phishingurl: every signal, the score bounds and the CLI contract."""
from __future__ import annotations

import io
import json
import pathlib
import sys

import pytest

import phishingurl_main as tool
from phishingurl_main import analyze, main, registrable_domain, risk_for, safe


def reasons(result: dict) -> str:
    return " | ".join(signal["reason"] for signal in result["signals"])


# --- clean input --------------------------------------------------------------

def test_clean_url_scores_zero():
    result = analyze("https://www.example.com/pricing")
    assert result["score"] == 0
    assert result["risk"] == "none"
    assert result["signals"] == []


def test_clean_url_on_a_co_in_domain_scores_zero():
    result = analyze("https://www.sbi.co.in/")
    assert result["score"] == 0, reasons(result)


# --- scheme -------------------------------------------------------------------

def test_plain_http_is_penalised():
    result = analyze("http://example.com/")
    assert result["score"] == 12
    assert "without TLS" in reasons(result)


def test_missing_scheme_is_reported_once():
    result = analyze("example.com/login")
    text = reasons(result)
    assert "no scheme given" in text
    assert "without TLS" not in text


def test_javascript_scheme_is_scored_without_crashing():
    result = analyze("javascript:alert(1)")
    assert result["score"] == 40
    assert "unusual scheme" in reasons(result)


def test_ftp_scheme_is_flagged():
    result = analyze("ftp://example.com/file")
    assert "unusual scheme" in reasons(result)
    assert result["score"] >= 40


# --- authority tricks ---------------------------------------------------------

def test_userinfo_before_the_host():
    result = analyze("https://paypal.com@evil.ru/login")
    assert "@" in reasons(result)
    assert result["score"] >= 30


def test_backslash_in_the_url():
    result = analyze("https://example.com\\@evil.ru/")
    assert "backslash" in reasons(result)


def test_percent_encoding_in_the_host():
    result = analyze("https://exa%6dple.com/")
    assert "percent-encoded" in reasons(result)


def test_ip_address_host():
    result = analyze("http://192.168.0.7/account/verify")
    assert "IP address" in reasons(result)
    assert result["score"] >= 25


def test_ipv6_host():
    result = analyze("http://[::1]/login")
    assert "IP address" in reasons(result)


def test_non_standard_port():
    result = analyze("https://example.com:8443/")
    assert "non-standard port" in reasons(result)


def test_standard_port_is_silent():
    assert analyze("https://example.com:443/")["signals"] == []


def test_non_numeric_port_does_not_crash():
    result = analyze("https://example.com:abc/")
    assert "not a number" in reasons(result)


# --- host shape ---------------------------------------------------------------

def test_punycode_host():
    result = analyze("https://xn--pypal-4ve.com/login")
    assert "punycode" in reasons(result)


def test_non_ascii_host():
    result = analyze("https://examp\u04c0e.com/")
    assert "non-ASCII" in reasons(result)


def test_suspicious_tld():
    result = analyze("https://example.tk/")
    assert "TLD .tk" in reasons(result)


def test_deep_subdomain_chain():
    result = analyze("https://a.b.c.d.example.com/")
    assert "subdomains" in reasons(result)


def test_hyphen_heavy_host():
    result = analyze("https://secure-login-verify-account.com/")
    assert "hyphens" in reasons(result)


def test_long_host_name():
    result = analyze("https://" + "a" * 45 + ".com/")
    assert "long host name" in reasons(result)


def test_digits_in_the_host():
    result = analyze("https://abc12345.com/")
    assert "digits in the host" in reasons(result)


# --- brand impersonation ------------------------------------------------------

def test_brand_outside_its_own_domain():
    result = analyze("https://paypal.com.account-verify.tk/login")
    assert 'brand name "paypal"' in reasons(result)
    assert registrable_domain("paypal.com.account-verify.tk") == "account-verify.tk"


def test_brand_on_its_own_domain_is_not_flagged():
    result = analyze("https://www.paypal.com/")
    assert "brand name" not in reasons(result)


def test_short_brand_matched_as_a_token():
    result = analyze("https://sbi-verify.xyz/")
    assert 'brand name "sbi"' in reasons(result)


def test_brand_inside_an_innocent_word_is_not_flagged():
    # "axis" appears inside "maxis"; it is not the brand being impersonated here.
    result = analyze("https://maxis.example.com/")
    assert "brand name" not in reasons(result)


# --- the rest of the URL ------------------------------------------------------

def test_phishing_keywords():
    result = analyze("https://example.com/login/verify-account")
    assert "phishing keywords" in reasons(result)


def test_keyword_points_are_capped():
    url = "https://example.com/login/verify/secure/account/update/confirm/password"
    result = analyze(url)
    keyword = [s for s in result["signals"] if "phishing keywords" in s["reason"]][0]
    assert keyword["points"] == 24


def test_long_url_is_penalised():
    result = analyze("https://example.com/" + "a" * 120)
    assert "long URL" in reasons(result)


def test_very_long_url_is_penalised_more():
    result = analyze("https://example.com/" + "a" * 220)
    assert "very long URL" in reasons(result)


def test_risky_download_extension():
    result = analyze("https://example.com/setup.exe")
    assert "download" in reasons(result)


def test_redirect_inside_the_query_string():
    result = analyze("https://example.com/go?url=https%3A%2F%2Fevil.ru%2F")
    assert "query string" in reasons(result)


# --- score and verdict --------------------------------------------------------

def test_risk_thresholds():
    assert risk_for(0) == "none"
    assert risk_for(14) == "none"
    assert risk_for(15) == "low"
    assert risk_for(39) == "low"
    assert risk_for(40) == "medium"
    assert risk_for(69) == "medium"
    assert risk_for(70) == "high"
    assert risk_for(100) == "high"


def test_score_never_exceeds_one_hundred():
    monster = ("http://user@192.168.0.7:8080/a/b/c/d.example.tk/"
               "login-verify-secure-account-update-confirm-password?url=https%3A%2F%2Fx.tk"
               + "&pad=" + "z" * 200 + "/setup.exe")
    result = analyze(monster)
    assert result["score"] == 100
    assert result["risk"] == "high"


def test_signals_are_ordered_by_points():
    result = analyze("http://paypal.com.account-verify.tk/login")
    points = [signal["points"] for signal in result["signals"]]
    assert points == sorted(points, reverse=True)


def test_every_signal_carries_a_reason():
    result = analyze("http://192.168.0.7/login-verify")
    assert result["signals"]
    assert all(signal["reason"].strip() for signal in result["signals"])


# --- input validation ---------------------------------------------------------

def test_empty_url_is_refused():
    with pytest.raises(ValueError):
        analyze("   ")


def test_overlong_url_is_refused():
    with pytest.raises(ValueError) as exc:
        analyze("https://example.com/" + "a" * tool.MAX_URL_LENGTH)
    assert "longer than" in str(exc.value)


def test_url_without_a_host_is_refused():
    with pytest.raises(ValueError):
        analyze("https:///only-a-path")


def test_control_characters_are_escaped_for_the_terminal():
    assert safe("a\x1b[31mb\x07") == "a\\x1b[31mb\\x07"
    assert "\x1b" not in safe("a\x1b[31mb")


def test_registrable_domain_handles_multi_part_suffixes():
    assert registrable_domain("www.sbi.co.in") == "sbi.co.in"
    assert registrable_domain("a.b.example.com") == "example.com"
    assert registrable_domain("localhost") == "localhost"


# --- the command line ---------------------------------------------------------

def test_text_output_lists_each_signal(capsys):
    assert main(["https://paypal.com.account-verify.tk/login"]) == 0
    out = capsys.readouterr().out
    assert "score" in out
    assert "+25" in out
    assert "brand name" in out


def test_clean_url_reports_no_signals(capsys):
    assert main(["https://www.example.com/"]) == 0
    assert "no signals" in capsys.readouterr().out


def test_json_output_is_parseable(capsys):
    assert main(["https://example.tk/login", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["summary"]["checked"] == 1
    assert payload["results"][0]["risk"] in ("low", "medium", "high")
    assert payload["results"][0]["signals"]


def test_escape_sequence_is_not_printed_raw(capsys):
    assert main(["https://example.com/\x1b[31mred"]) == 0
    out = capsys.readouterr().out
    assert "\x1b" not in out
    assert "\\x1b" in out


def test_urls_are_read_from_stdin(monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO("https://example.tk/\nhttps://example.com/\n"))
    assert main([]) == 0
    out = capsys.readouterr().out
    assert "2 URL(s) checked" in out


def test_urls_are_read_from_a_file(tmp_path, capsys):
    listing = tmp_path / "urls.txt"
    listing.write_text("https://example.tk/login\n\nhttps://www.example.com/\n")
    assert main(["--from-file", str(listing)]) == 0
    assert "2 URL(s) checked" in capsys.readouterr().out


def test_missing_file_is_a_clean_error(tmp_path):
    with pytest.raises(SystemExit) as exc:
        main(["--from-file", str(tmp_path / "nope.txt")])
    assert exc.value.code != 0


def test_oversized_file_is_refused(tmp_path):
    big = tmp_path / "big.txt"
    big.write_text("x" * (tool.MAX_INPUT_BYTES + 10))
    with pytest.raises(SystemExit) as exc:
        main(["--from-file", str(big)])
    assert "larger than 1 MiB" in str(exc.value)


def test_no_urls_is_exit_two(monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO(""))
    assert main([]) == 2
    assert "no URLs given" in capsys.readouterr().err


def test_too_many_urls_is_exit_two(monkeypatch, capsys):
    many = ["https://example.com/"] * (tool.MAX_URLS + 1)
    assert main(many) == 2
    assert "split the list" in capsys.readouterr().err


def test_bad_url_is_skipped_and_exit_two(capsys):
    assert main(["https://example.com/", "https:///no-host"]) == 2
    out = capsys.readouterr().out
    assert "skipped" in out
    assert "1 URL(s) skipped" in out


def test_fail_over_exits_one_on_a_bad_url(capsys):
    assert main(["--fail-over", "50", "http://paypal.com.account-verify.tk/login"]) == 1
    assert "risk high" in capsys.readouterr().out or "risk medium" in capsys.readouterr().out


def test_fail_over_exits_zero_when_under_the_threshold(capsys):
    assert main(["--fail-over", "50", "https://www.example.com/"]) == 0


def test_fail_over_out_of_range_is_exit_two(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--fail-over", "101", "https://example.com/"])
    assert exc.value.code == 2


def test_help_exits_zero(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--help"])
    assert exc.value.code == 0
    assert "--fail-over" in capsys.readouterr().out


# --- the tool stays offline ---------------------------------------------------

def test_the_tool_makes_no_network_call_and_starts_no_process():
    source = pathlib.Path(tool.__file__).read_text(encoding="utf-8")
    for forbidden in ("urllib.request", "socket", "http.client", "subprocess",
                      "os.system", "eval(", "exec(", "pickle"):
        assert forbidden not in source, forbidden


def test_the_tool_writes_no_file():
    source = pathlib.Path(tool.__file__).read_text(encoding="utf-8")
    for forbidden in ('"w"', "'w'", '"a"', "write_text", "write_bytes", "os.remove"):
        assert forbidden not in source, forbidden
