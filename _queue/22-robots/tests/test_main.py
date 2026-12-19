import io
import json
import sys
import time

import pytest

import robots_main as cli


SAMPLE = """# example.com/robots.txt
User-agent: *
Disallow: /admin/
Disallow: /tmp
Allow: /tmp/public/
Disallow: /*.pdf$
Crawl-delay: 2

User-agent: Googlebot
Disallow: /private/
Allow: /private/about

User-agent: *
Disallow: /cart

Sitemap: https://example.com/sitemap.xml
"""


def codes(report):
    return {issue.code for issue in report.issues}


# --- parsing ---------------------------------------------------------------

def test_parses_groups_rules_and_sitemap():
    report = cli.parse(SAMPLE, "robots.txt")
    assert len(report.groups) == 3
    assert report.rule_count == 7
    assert report.sitemaps[0]["url"] == "https://example.com/sitemap.xml"


def test_comments_and_blank_lines_are_ignored():
    report = cli.parse("# just a comment\n\n   \nUser-agent: *\nDisallow: /a  # trailing\n")
    assert report.groups[0].rules[0].pattern == "/a"
    assert "bad-line" not in codes(report)


def test_bom_and_crlf_are_handled():
    text = "\ufeffUser-agent: *\r\nDisallow: /a\r\n"
    report = cli.parse(text)
    assert report.groups[0].agents == ["*"]
    assert report.groups[0].rules[0].pattern == "/a"


def test_consecutive_user_agent_lines_share_one_group():
    report = cli.parse("User-agent: A\nUser-agent: B\nDisallow: /x\n")
    assert len(report.groups) == 1
    assert report.groups[0].agents == ["A", "B"]


def test_rules_before_any_user_agent_are_reported():
    report = cli.parse("Disallow: /x\nUser-agent: *\nDisallow: /y\n")
    assert "rule-without-agent" in codes(report)
    assert report.rule_count == 1


def test_empty_disallow_means_allow_everything():
    report = cli.parse("User-agent: *\nDisallow:\nSitemap: https://e.com/s.xml\n")
    assert report.rule_count == 0
    assert "empty-disallow" in codes(report)


def test_unknown_directive_is_reported_but_survives():
    report = cli.parse("User-agent: *\nChange-freq: daily\nDisallow: /a\n")
    assert "unknown-directive" in codes(report)
    assert report.rule_count == 1


def test_bad_crawl_delay_is_reported():
    report = cli.parse("User-agent: *\nCrawl-delay: soon\nDisallow: /a\n")
    assert "bad-crawl-delay" in codes(report)


def test_negative_crawl_delay_is_reported():
    report = cli.parse("User-agent: *\nCrawl-delay: -1\nDisallow: /a\n")
    assert "bad-crawl-delay" in codes(report)


def test_slow_crawl_delay_is_a_low_finding():
    report = cli.parse("User-agent: *\nCrawl-delay: 120\nDisallow: /a\n")
    assert "slow-crawl-delay" in codes(report)


def test_duplicate_rule_is_reported_once_per_group():
    report = cli.parse("User-agent: *\nDisallow: /a\nDisallow: /a\n")
    assert "duplicate-rule" in codes(report)


def test_duplicate_across_groups_is_not_a_duplicate():
    report = cli.parse("User-agent: A\nDisallow: /a\n\nUser-agent: B\nDisallow: /a\n")
    assert "duplicate-rule" not in codes(report)


def test_pattern_without_leading_slash_is_reported():
    report = cli.parse("User-agent: *\nDisallow: admin\n")
    assert "pattern-not-absolute" in codes(report)


def test_dollar_in_the_middle_is_reported():
    report = cli.parse("User-agent: *\nDisallow: /a$b\n")
    assert "dollar-in-middle" in codes(report)


def test_non_http_sitemap_is_a_medium_finding():
    report = cli.parse("User-agent: *\nDisallow: /a\nSitemap: /sitemap.xml\n")
    assert "bad-sitemap" in codes(report)


# --- findings --------------------------------------------------------------

def test_whole_site_block_for_everyone_is_high():
    report = cli.parse("User-agent: *\nDisallow: /\nSitemap: https://e.com/s.xml\n")
    assert "whole-site-block" in codes(report)
    assert report.issues[0].severity == "high"


def test_whole_site_block_for_one_agent_is_medium():
    report = cli.parse(
        "User-agent: *\nDisallow: /a\nSitemap: https://e.com/s.xml\n\n"
        "User-agent: BadBot\nDisallow: /\n"
    )
    severities = {issue.code: issue.severity for issue in report.issues}
    assert severities["agent-site-block"] == "medium"


def test_missing_sitemap_is_reported():
    report = cli.parse("User-agent: *\nDisallow: /a\n")
    assert "no-sitemap" in codes(report)


def test_missing_wildcard_group_is_reported():
    report = cli.parse(
        "User-agent: Googlebot\nDisallow: /a\nSitemap: https://e.com/s.xml\n"
    )
    assert "no-wildcard-group" in codes(report)


def test_empty_file_is_reported():
    report = cli.parse("")
    assert "no-groups" in codes(report)


def test_group_without_rules_is_reported():
    report = cli.parse(
        "User-agent: *\nDisallow: /a\n\nUser-agent: QuietBot\nSitemap: https://e.com/s.xml\n"
    )
    assert "group-without-rules" in codes(report)


def test_redundant_allow_is_reported():
    report = cli.parse("User-agent: *\nAllow: /a\nDisallow: /a\nSitemap: https://e.com/s.xml\n")
    assert "redundant-allow" in codes(report)


def test_findings_are_sorted_high_first():
    report = cli.parse("User-agent: *\nDisallow: /\n")
    ranks = [cli.SEVERITY_RANK[issue.severity] for issue in report.issues]
    assert ranks == sorted(ranks, reverse=True)


def test_large_file_is_reported():
    body = "User-agent: *\nDisallow: /a\nSitemap: https://e.com/s.xml\n"
    report = cli.parse(body, "big", cli.CRAWLER_READ_LIMIT + 1)
    assert "large-file" in codes(report)


def test_rule_cap_stops_parsing():
    body = "User-agent: *\n" + "Disallow: /a\n" * (cli.MAX_RULES + 10)
    report = cli.parse(body)
    assert report.truncated is True
    assert report.rule_count == cli.MAX_RULES
    assert "truncated" in codes(report)


def test_overlong_pattern_is_truncated():
    body = "User-agent: *\nDisallow: /{0}\n".format("a" * (cli.MAX_PATTERN + 50))
    report = cli.parse(body)
    assert len(report.groups[0].rules[0].pattern) == cli.MAX_PATTERN
    assert "long-pattern" in codes(report)


# --- matching --------------------------------------------------------------

@pytest.mark.parametrize(
    "path,expected",
    [
        ("/admin/users", False),
        ("/tmp/notes.txt", False),
        ("/tmp/public/index.html", True),
        ("/brochure.pdf", False),
        ("/brochures/2026.pdf", False),
        ("/blog/hello", True),
    ],
)
def test_wildcard_agent_matching(path, expected):
    report = cli.parse(SAMPLE)
    allowed, _rule = cli.evaluate(
        [rule for group in cli.select_groups(report.groups, "SomeBot") for rule in group.rules],
        path,
    )
    assert allowed is expected


def test_specific_agent_beats_wildcard():
    report = cli.parse(SAMPLE)
    google_rules = [
        rule for group in cli.select_groups(report.groups, "Googlebot") for rule in group.rules
    ]
    assert cli.evaluate(google_rules, "/admin/users")[0] is True
    assert cli.evaluate(google_rules, "/private/secret")[0] is False


def test_groups_with_the_same_agent_are_merged():
    report = cli.parse(SAMPLE)
    groups = cli.select_groups(report.groups, "UnknownBot")
    assert len(groups) == 2
    patterns = {rule.pattern for group in groups for rule in group.rules}
    assert "/cart" in patterns


def test_no_groups_means_everything_is_allowed():
    report = cli.parse("")
    assert cli.select_groups(report.groups, "Googlebot") == []
    assert cli.evaluate([], "/anything")[0] is True


def test_longer_pattern_wins():
    rules = [cli.Rule(False, "/a", 1), cli.Rule(True, "/a/b", 2)]
    assert cli.evaluate(rules, "/a/b/c")[0] is True


def test_allow_wins_a_tie():
    rules = [cli.Rule(False, "/a", 1), cli.Rule(True, "/a", 2)]
    assert cli.evaluate(rules, "/a")[0] is True


def test_dollar_anchors_the_end():
    rules = [cli.Rule(False, "/page$", 1)]
    assert cli.evaluate(rules, "/page")[0] is False
    assert cli.evaluate(rules, "/page2")[0] is True


def test_wildcards_collapse_and_never_blow_up():
    rules = [cli.Rule(False, "/" + "*" * 200 + "x", 1)]
    assert cli.evaluate(rules, "/y" * 500 + "/x")[0] is False


def test_query_strings_are_part_of_the_path():
    rules = [cli.Rule(False, "/search?q=", 1)]
    assert cli.evaluate(rules, "/search?q=robots")[0] is False
    assert cli.evaluate(rules, "/search")[0] is True


def test_normalise_path_accepts_urls_and_bare_paths():
    assert cli.normalise_path("admin") == "/admin"
    assert cli.normalise_path("https://example.com/a/b?x=1") == "/a/b?x=1"
    assert cli.normalise_path("https://example.com") == "/"
    assert cli.normalise_path("") == "/"


def test_case_of_agent_tokens_is_ignored():
    report = cli.parse("User-agent: GoogleBot\nDisallow: /x\n")
    assert cli.select_groups(report.groups, "googlebot")


# --- command line ----------------------------------------------------------

def write(tmp_path, text):
    path = tmp_path / "robots.txt"
    path.write_text(text, encoding="utf-8")
    return str(path)


def test_main_reports_and_exits_zero(tmp_path, capsys):
    path = write(
        tmp_path,
        "User-agent: *\nDisallow: /admin/\nSitemap: https://e.com/s.xml\n",
    )
    assert cli.main([path, "--test", "/blog"]) == 0
    out = capsys.readouterr().out
    assert "Groups" in out and "Sitemap" in out and "ALLOWED" in out


def test_main_exits_one_on_a_high_finding(tmp_path):
    path = write(tmp_path, "User-agent: *\nDisallow: /\nSitemap: https://e.com/s.xml\n")
    assert cli.main([path]) == 1


def test_main_exits_one_when_a_tested_path_is_blocked(tmp_path):
    path = write(
        tmp_path,
        "User-agent: *\nDisallow: /admin/\nSitemap: https://e.com/s.xml\n",
    )
    assert cli.main([path, "--test", "/admin/users"]) == 1


def test_fail_on_none_never_fails_on_findings(tmp_path):
    path = write(tmp_path, "User-agent: *\nDisallow: /\nSitemap: https://e.com/s.xml\n")
    assert cli.main([path, "--fail-on", "none"]) == 0


def test_fail_on_low_catches_small_findings(tmp_path):
    path = write(
        tmp_path,
        "User-agent: *\nDisallow: /a\nSitemap: https://e.com/s.xml\nChange-freq: daily\n",
    )
    assert cli.main([path, "--fail-on", "low"]) == 1


def test_main_rejects_a_missing_file(capsys):
    assert cli.main(["/no/such/robots.txt"]) == 2
    assert "robots:" in capsys.readouterr().err


def test_main_rejects_a_directory(tmp_path, capsys):
    assert cli.main([str(tmp_path)]) == 2
    assert "directory" in capsys.readouterr().err


def test_main_rejects_an_oversized_file(tmp_path, capsys):
    path = tmp_path / "big.txt"
    path.write_bytes(b"a" * (cli.MAX_BYTES + 1))
    assert cli.main([str(path)]) == 2
    assert "larger than" in capsys.readouterr().err


def test_json_output_is_valid(tmp_path, capsys):
    path = write(
        tmp_path,
        "User-agent: *\nDisallow: /admin/\nSitemap: https://e.com/s.xml\n",
    )
    assert cli.main([path, "--json", "--test", "/admin/x"]) == 1
    data = json.loads(capsys.readouterr().out)
    assert data["groups"][0]["agents"] == ["*"]
    assert data["tests"][0]["allowed"] is False
    assert data["tests"][0]["rule"] == "Disallow: /admin/"


def test_stdin_input(monkeypatch, capsys):
    class FakeStdin:
        buffer = io.BytesIO(
            b"User-agent: *\nDisallow: /admin/\nSitemap: https://e.com/s.xml\n"
        )

    monkeypatch.setattr(sys, "stdin", FakeStdin())
    assert cli.main(["-", "--test", "/admin/users"]) == 1
    assert "BLOCKED" in capsys.readouterr().out


def test_agent_flag_changes_the_answer(tmp_path, capsys):
    path = write(
        tmp_path,
        "User-agent: *\nDisallow: /admin/\n\n"
        "User-agent: Googlebot\nDisallow: /private/\n\n"
        "Sitemap: https://e.com/s.xml\n",
    )
    assert cli.main([path, "--agent", "Googlebot", "--test", "/admin/x"]) == 0
    assert "ALLOWED" in capsys.readouterr().out


# --- matcher regressions ---------------------------------------------------

def test_glob_matcher_handles_prefix_and_anchor():
    assert cli.path_matches("/admin/", "/admin/users")
    assert cli.path_matches("/admin/$", "/admin/")
    assert not cli.path_matches("/admin/$", "/admin/users")
    assert cli.path_matches("/*.pdf$", "/docs/a.pdf")
    assert not cli.path_matches("/*.pdf$", "/docs/a.pdf?x=1")


def test_collapsed_wildcards_behave_the_same():
    assert cli.path_matches("/a**b", "/aXXb") == cli.path_matches("/a*b", "/aXXb")


def test_adversarial_pattern_cannot_hang_the_matcher():
    """Regression: the old regex matcher backtracked for minutes on this pattern."""
    pattern = "/" + "*a" * 500 + "b"
    start = time.monotonic()
    cli.evaluate([cli.Rule(False, pattern, 1)], "/" + "a" * 20000)
    assert time.monotonic() - start < 2.0


def test_a_very_long_path_is_capped():
    start = time.monotonic()
    allowed, _rule = cli.evaluate([cli.Rule(False, "/admin/", 1)], "/" + "x" * 1_000_000)
    assert allowed is True
    assert time.monotonic() - start < 2.0
