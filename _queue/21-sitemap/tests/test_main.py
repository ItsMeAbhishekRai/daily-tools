import io
import json
import sys

import pytest

import sitemap_main as cli

URLSET = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>https://example.com/</loc>
    <lastmod>2026-12-01</lastmod>
    <changefreq>daily</changefreq>
    <priority>1.0</priority>
  </url>
  <url>
    <loc>https://example.com/pricing</loc>
    <lastmod>2026-12-14T09:30:00+05:30</lastmod>
  </url>
</urlset>
"""

INDEX = """<?xml version="1.0" encoding="UTF-8"?>
<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <sitemap>
    <loc>https://example.com/sitemap-pages.xml</loc>
    <lastmod>2026-12-01</lastmod>
  </sitemap>
  <sitemap>
    <loc>https://example.com/sitemap-posts.xml</loc>
  </sitemap>
</sitemapindex>
"""


def write(tmp_path, name, text):
    target = tmp_path / name
    target.write_text(text, encoding="utf-8")
    return target


def urlset(*entries):
    body = "".join("<url><loc>{0}</loc></url>".format(loc) for loc in entries)
    return '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{0}</urlset>'.format(body)


# --- the happy path ---------------------------------------------------------

def test_valid_sitemap_exits_zero(tmp_path, capsys):
    path = write(tmp_path, "sitemap.xml", URLSET)
    assert cli.main([str(path)]) == 0
    out = capsys.readouterr().out
    assert "urlset, 2 entries" in out
    assert "0 errors, 0 warnings" in out


def test_valid_index_exits_zero(tmp_path, capsys):
    path = write(tmp_path, "sitemap-index.xml", INDEX)
    assert cli.main([str(path)]) == 0
    assert "sitemapindex, 2 entries" in capsys.readouterr().out


def test_namespace_is_optional(tmp_path):
    path = write(tmp_path, "plain.xml", "<urlset><url><loc>https://a.example/x</loc></url></urlset>")
    assert cli.main([str(path)]) == 0


def test_document_from_stdin(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO(URLSET))
    assert cli.main([]) == 0
    assert "urlset, 2 entries" in capsys.readouterr().out


# --- problems the tool exists to find ---------------------------------------

def test_duplicate_loc_is_an_error(tmp_path, capsys):
    path = write(tmp_path, "s.xml", urlset("https://example.com/a", "https://example.com/a"))
    assert cli.main([str(path)]) == 1
    out = capsys.readouterr().out
    assert "duplicate <loc>" in out
    assert "entry 2" in out


def test_missing_loc_is_an_error(tmp_path):
    path = write(tmp_path, "s.xml",
                 '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url>'
                 "<lastmod>2026-01-01</lastmod></url></urlset>")
    assert cli.main([str(path)]) == 1


def test_relative_and_unsupported_schemes_are_errors():
    assert cli.check_loc("/about") == [
        ("error", "<loc> is not an absolute URL: /about")
    ]
    assert cli.check_loc("ftp://example.com/a")[0][0] == "error"
    assert cli.check_loc("https://example.com/a") == []


def test_whitespace_in_a_loc_is_an_error():
    levels = [level for level, _ in cli.check_loc("https://example.com/a b")]
    assert levels == ["error"]


def test_overlong_loc_is_only_a_warning():
    long_url = "https://example.com/" + "a" * 2100
    assert cli.check_loc(long_url)[0][0] == "warning"


def test_impossible_dates_are_reported():
    assert "not a real date" in cli.check_lastmod("2026-13-01")
    assert "not a real date" in cli.check_lastmod("2026-02-30")
    assert "W3C datetime" in cli.check_lastmod("01/12/2026")
    assert "cannot exist" in cli.check_lastmod("2026-12-01T25:00:00Z")


def test_acceptable_lastmod_forms():
    for value in ("2026-12-01", "2026-12-01T09:30:00Z", "2026-12-01T09:30:00+05:30",
                  "2026-12-01T09:30:00.123-08:00"):
        assert cli.check_lastmod(value) is None


def test_changefreq_and_priority_ranges():
    assert cli.check_changefreq("hourly") is None
    assert "not one of" in cli.check_changefreq("sometimes")
    assert cli.check_priority("0.5") is None
    assert cli.check_priority("1") is None
    assert "outside 0.0-1.0" in cli.check_priority("1.5")
    assert "not a number" in cli.check_priority("high")


def test_unknown_element_is_a_warning(tmp_path, capsys):
    text = ('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url>'
            "<loc>https://example.com/</loc><image>hero.png</image></url></urlset>")
    path = write(tmp_path, "s.xml", text)
    assert cli.main([str(path)]) == 0
    assert "<image> is not a urlset element" in capsys.readouterr().out


def test_mixed_hosts_warn_and_strict_fails(tmp_path, capsys):
    path = write(tmp_path, "s.xml", urlset("https://a.example/x", "https://b.example/y"))
    assert cli.main([str(path)]) == 0
    assert "2 different hosts" in capsys.readouterr().out
    assert cli.main([str(path), "--strict"]) == 1


def test_strict_passes_a_clean_file(tmp_path):
    path = write(tmp_path, "s.xml", URLSET)
    assert cli.main([str(path), "--strict"]) == 0


# --- the protocol limits ----------------------------------------------------

def test_entry_limit_is_enforced(tmp_path):
    path = write(tmp_path, "s.xml", urlset("https://example.com/a", "https://example.com/b"))
    report = cli.check(str(path), path.read_bytes(), max_entries=1)
    assert any("the protocol allows 1 per file" in item["message"] for item in report["errors"])


def test_oversized_document_is_refused_before_it_is_parsed(tmp_path):
    path = write(tmp_path, "big.xml", "<urlset>" + "x" * 500 + "</urlset>")
    with pytest.raises(cli.SitemapError) as exc:
        cli.read_document(str(path), max_bytes=100)
    assert "50 MB uncompressed" in str(exc.value)


def test_real_entry_limit_matches_the_protocol():
    assert cli.MAX_ENTRIES == 50000
    assert cli.MAX_BYTES == 50 * 1024 * 1024


# --- input the tool must refuse, not choke on -------------------------------

def test_doctype_is_refused(tmp_path, capsys):
    bomb = ('<?xml version="1.0"?><!DOCTYPE urlset [<!ENTITY a "aaaa">]>'
            '<urlset><url><loc>https://example.com/&a;</loc></url></urlset>')
    path = write(tmp_path, "bomb.xml", bomb)
    assert cli.main([str(path)]) == 2
    assert "declares a DTD" in capsys.readouterr().err


def test_entity_reference_without_doctype_is_refused(tmp_path):
    path = write(tmp_path, "e.xml", '<urlset><url><loc>https://a.example/&boom;</loc></url></urlset>')
    assert cli.main([str(path)]) == 2


def test_broken_xml_is_an_error_exit(tmp_path, capsys):
    path = write(tmp_path, "bad.xml", "<urlset><url><loc>https://a.example/</url></urlset>")
    assert cli.main([str(path)]) == 2
    assert "not well-formed XML" in capsys.readouterr().err


def test_wrong_root_element_is_refused(tmp_path, capsys):
    path = write(tmp_path, "rss.xml", "<rss><channel/></rss>")
    assert cli.main([str(path)]) == 2
    assert "not <urlset> or <sitemapindex>" in capsys.readouterr().err


def test_missing_file_is_an_error_exit(tmp_path, capsys):
    assert cli.main([str(tmp_path / "nope.xml")]) == 2
    assert "sitemap:" in capsys.readouterr().err


def test_empty_document_is_refused(tmp_path):
    path = write(tmp_path, "empty.xml", "")
    assert cli.main([str(path)]) == 2


# --- output ------------------------------------------------------------------

def test_json_output_is_machine_readable(tmp_path, capsys):
    path = write(tmp_path, "s.xml", urlset("https://example.com/a", "https://example.com/a"))
    assert cli.main([str(path), "--json"]) == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["kind"] == "urlset"
    assert payload["entries"] == 2
    assert payload["ok"] is False
    assert payload["errors"][0]["field"] == "loc"


def test_json_ok_flag_respects_strict(tmp_path, capsys):
    path = write(tmp_path, "s.xml", urlset("https://a.example/x", "https://b.example/y"))
    cli.main([str(path), "--json"])
    assert json.loads(capsys.readouterr().out)["ok"] is True
    cli.main([str(path), "--json", "--strict"])
    assert json.loads(capsys.readouterr().out)["ok"] is False


def test_max_issues_truncates_the_list(tmp_path, capsys):
    path = write(tmp_path, "s.xml",
                 urlset(*["/rel{0}".format(n) for n in range(10)]))
    assert cli.main([str(path), "--max-issues", "3"]) == 1
    out = capsys.readouterr().out
    assert out.count("ERROR") == 3
    assert "and 7 more" in out


def test_summary_uses_the_singular_for_one_problem(tmp_path, capsys):
    path = write(tmp_path, "s.xml", urlset("https://example.com/a", "https://example.com/a"))
    cli.main([str(path)])
    assert "1 error, 0 warnings" in capsys.readouterr().out


def test_single_entry_summary_is_not_plural(tmp_path, capsys):
    path = write(tmp_path, "s.xml", urlset("https://example.com/a"))
    cli.main([str(path)])
    assert "urlset, 1 entry," in capsys.readouterr().out


def test_human_bytes():
    assert cli._human_bytes(512) == "512 bytes"
    assert cli._human_bytes(2048) == "2.0 KB"
    assert cli._human_bytes(3 * 1024 * 1024) == "3.0 MB"
