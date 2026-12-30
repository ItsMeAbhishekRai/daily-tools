import io
import json
import sys

import pytest

import logtriage_main as cli


def line(minutes, seconds, message):
    return "2026-12-30T09:{0}:{1}+05:30 {2}".format(minutes, seconds, message)


# Six lines: one message five times, and one line that appears once.
SAMPLE = "\n".join([
    line("01", "11", "sshd[1234]: Accepted password for alice from 203.0.113.7 port 51234 ssh2"),
    line("02", "12", "sshd[1235]: Accepted password for alice from 203.0.113.7 port 51235 ssh2"),
    line("03", "13", "sshd[1236]: Accepted password for alice from 198.51.100.9 port 40001 ssh2"),
    line("04", "14", "sshd[1237]: Accepted password for alice from 192.0.2.5 port 51236 ssh2"),
    line("05", "15", "sshd[1238]: Accepted password for alice from 203.0.113.7 port 51237 ssh2"),
    line("06", "16", "kernel: Out of memory: Killed process 4242 (java) total-vm:8123kB"),
]) + "\n"

# A log long enough for the late rule: 20 heartbeats, then a new message twice.
LATE_LOG = ["app: heartbeat ok"] * 20 + [
    "postfix/smtpd[900]: connect from unknown[192.0.2.77]",
    "postfix/smtpd[901]: connect from unknown[192.0.2.78]",
]


def write(tmp_path, name, text):
    target = tmp_path / name
    target.write_text(text, encoding="utf-8")
    return target


# --- masking ----------------------------------------------------------------

def test_template_masks_timestamps_ips_and_numbers():
    got = cli.template(
        "2026-12-30T09:01:11+05:30 sshd[1234]: Accepted for alice from 203.0.113.7 port 51234")
    assert got == "<TS> sshd[<NUM>]: Accepted for alice from <IP> port <NUM>"


def test_template_masks_access_log_stamp():
    got = cli.template('203.0.113.7 - - [30/Dec/2026:09:01:11 +0530] "GET /a/42 HTTP/1.1" 200 512')
    assert got == '<IP> - - <TS> "GET /a/<NUM> HTTP/<NUM>" <NUM> <NUM>'


def test_template_masks_syslog_stamp():
    got = cli.template("Dec 30 09:33:07 host app[77]: started")
    assert got == "<TS> host app[<NUM>]: started"


def test_template_masks_uuid_and_hex_ids():
    got = cli.template("request 3f2504e0-4f89-11d3-9a0c-0305e82c3301 failed, hash deadbeefcafe, 0x1F")
    assert got == "request <UUID> failed, hash <HEX>, <HEX>"


def test_template_keeps_pure_numbers_as_numbers():
    """An eight-digit count is a number, not a hex id."""
    assert cli.template("processed 12345678 rows") == "processed <NUM> rows"


def test_template_masks_email():
    assert cli.template("mail from ops@example.com bounced") == "mail from <EMAIL> bounced"


def test_template_collapses_whitespace():
    assert cli.template("a\t  b   c") == "a b c"


def test_same_message_different_arguments_is_one_template():
    first = cli.template("sshd[1]: Accepted password for alice from 203.0.113.7 port 22 ssh2")
    second = cli.template("sshd[99]: Accepted password for alice from 198.51.100.9 port 40000 ssh2")
    assert first == second


def test_different_message_is_a_different_template():
    assert cli.template("sshd[1]: Accepted password for alice") != \
        cli.template("sshd[1]: Failed password for alice")


# --- clustering -------------------------------------------------------------

def test_scan_counts_and_ranks_templates():
    report = cli.scan(SAMPLE.splitlines())
    assert report["lines"] == 6
    assert report["templates"] == 2
    top = report["top"][0]
    assert top["count"] == 5
    assert top["percent"] == 83.3
    assert top["first"] == 1


def test_scan_marks_a_once_seen_template_rare():
    report = cli.scan(SAMPLE.splitlines())
    assert report["unusual_count"] == 1
    item = report["unusual"][0]
    assert item["reasons"] == ["rare"]
    assert item["count"] == 1
    assert item["first"] == 6
    assert "Out of memory" in item["samples"][0]["text"]
    assert item["samples"][0]["line"] == 6


def test_scan_rare_max_widens_what_counts_as_rare():
    assert cli.scan(SAMPLE.splitlines(), rare_max=1)["unusual_count"] == 1
    report = cli.scan(SAMPLE.splitlines(), rare_max=5)
    assert report["unusual_count"] == 2
    assert all(item["reasons"] == ["rare"] for item in report["unusual"])


def test_scan_rare_max_zero_turns_the_rare_rule_off():
    report = cli.scan(SAMPLE.splitlines(), rare_max=0)
    assert report["unusual"] == []


def test_scan_marks_a_template_that_first_appears_late():
    report = cli.scan(LATE_LOG, late_window=10)
    assert report["unusual_count"] == 1
    item = report["unusual"][0]
    assert item["reasons"] == ["late"]
    assert item["count"] == 2
    assert item["first"] == 21
    assert item["first_percent"] == 95.5


def test_scan_late_window_zero_disables_the_late_rule():
    report = cli.scan(LATE_LOG, late_window=0)
    assert report["unusual"] == []


def test_scan_late_rule_needs_a_log_with_a_start():
    """Six lines: the last 10% is one line and means nothing."""
    report = cli.scan(SAMPLE.splitlines(), rare_max=0, late_window=10)
    assert report["lines"] < cli.LATE_MIN_LINES
    assert report["unusual"] == []


def test_scan_a_late_template_that_takes_over_is_not_unusual():
    """New, but already a fifth of the log: the new normal, not an anomaly."""
    lines = ["app: heartbeat ok"] * 20 + ["app: migration step {0} applied".format(n) for n in range(1, 21)]
    report = cli.scan(lines, rare_max=0, late_window=50)
    assert report["templates"] == 2
    assert report["unusual"] == []


def test_scan_skips_blank_lines_and_counts_them():
    report = cli.scan(["a b", "", "   ", "a b"])
    assert report["lines"] == 2
    assert report["blank_lines"] == 2
    assert report["templates"] == 1


def test_scan_keeps_a_non_log_line_as_its_own_template():
    report = cli.scan(["a b", "???", "a b"])
    assert report["templates"] == 2
    assert report["unusual"][0]["template"] == "???"


def test_scan_truncates_at_max_lines():
    report = cli.scan(["x"] * 10, max_lines=4)
    assert report["lines"] == 4
    assert report["truncated"] is True


def test_scan_reports_no_truncation_below_the_limit():
    report = cli.scan(["x"] * 4, max_lines=4)
    assert report["truncated"] is False


def test_scan_cuts_an_absurdly_long_line():
    report = cli.scan(["start " + "a" * 20000])
    assert report["lines"] == 1
    assert len(report["unusual"][0]["template"]) < cli.MAX_LINE_CHARS + 100


def test_scan_keeps_at_most_two_samples():
    report = cli.scan(["a {0}".format(number) for number in range(5)])
    assert len(report["top"][0]["samples"]) == 2


def test_scan_top_limits_the_ranking():
    report = cli.scan(["one", "two", "three"], top=2)
    assert len(report["top"]) == 2
    assert report["templates"] == 3


def test_scan_empty_input_has_no_unusual_templates():
    report = cli.scan([])
    assert report["lines"] == 0
    assert report["templates"] == 0
    assert report["unusual"] == []


# --- the command line -------------------------------------------------------

def test_main_prints_a_report_and_exits_one_when_something_is_unusual(tmp_path, capsys):
    path = write(tmp_path, "auth.log", SAMPLE)
    assert cli.main([str(path)]) == 1
    out = capsys.readouterr().out
    assert "logtriage: 6 lines, 2 templates, 1 unusual" in out
    assert "TOP TEMPLATES" in out
    assert "UNUSUAL TEMPLATES (1)" in out
    assert "rare: seen 1 time, line 6" in out
    assert "line 6: 2026-12-30T09:06:16+05:30 kernel: Out of memory" in out


def test_main_exits_zero_when_every_template_repeats(tmp_path, capsys):
    path = write(tmp_path, "quiet.log", "app: heartbeat ok\n" * 5)
    assert cli.main([str(path)]) == 0
    out = capsys.readouterr().out
    assert "UNUSUAL TEMPLATES (0)" in out
    assert "nothing stands out" in out


def test_main_reads_stdin(monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO(SAMPLE))
    assert cli.main([]) == 1
    assert "6 lines" in capsys.readouterr().out


def test_main_json_output_is_parseable(tmp_path, capsys):
    path = write(tmp_path, "auth.log", SAMPLE)
    assert cli.main([str(path), "--json"]) == 1
    report = json.loads(capsys.readouterr().out)
    assert report["lines"] == 6
    assert report["unusual_count"] == 1
    assert report["unusual"][0]["reasons"] == ["rare"]
    assert report["top"][0]["count"] == 5


def test_main_missing_file_is_exit_two(tmp_path, capsys):
    missing = tmp_path / "nope.log"
    assert cli.main([str(missing)]) == 2
    err = capsys.readouterr().err
    assert err.startswith("logtriage:")
    assert "nope.log" in err


def test_main_empty_input_is_exit_two(tmp_path, capsys):
    path = write(tmp_path, "empty.log", "\n\n")
    assert cli.main([str(path)]) == 2
    assert "no log lines found" in capsys.readouterr().err


def test_main_reads_a_directory_as_an_error(tmp_path, capsys):
    assert cli.main([str(tmp_path)]) == 2
    assert capsys.readouterr().err.startswith("logtriage:")


def test_main_rejects_a_bad_late_window(tmp_path):
    path = write(tmp_path, "auth.log", SAMPLE)
    with pytest.raises(SystemExit) as exc:
        cli.main([str(path), "--late-window", "150"])
    assert exc.value.code == 2


def test_main_rejects_a_bad_top(tmp_path):
    path = write(tmp_path, "auth.log", SAMPLE)
    with pytest.raises(SystemExit) as exc:
        cli.main([str(path), "--top", "0"])
    assert exc.value.code == 2


def test_main_rejects_a_negative_rare_max(tmp_path):
    path = write(tmp_path, "auth.log", SAMPLE)
    with pytest.raises(SystemExit) as exc:
        cli.main([str(path), "--rare-max", "-1"])
    assert exc.value.code == 2


def test_main_rejects_a_bad_max_lines(tmp_path):
    path = write(tmp_path, "auth.log", SAMPLE)
    with pytest.raises(SystemExit) as exc:
        cli.main([str(path), "--max-lines", "0"])
    assert exc.value.code == 2


def test_main_reports_truncation(tmp_path, capsys):
    path = write(tmp_path, "big.log", SAMPLE + SAMPLE)
    assert cli.main([str(path), "--max-lines", "7"]) == 1
    out = capsys.readouterr().out
    assert "stopped at --max-lines 7" in out
    assert "logtriage: 7 lines" in out


def test_main_reads_invalid_utf8_without_crashing(tmp_path, capsys):
    path = tmp_path / "binary.log"
    path.write_bytes(b"app: ok\n\xff\xfe broken bytes\n")
    assert cli.main([str(path)]) in (0, 1)
    assert "2 lines" in capsys.readouterr().out


def test_render_is_plain_text_without_ansi_escapes(tmp_path, capsys):
    path = write(tmp_path, "auth.log", SAMPLE)
    cli.main([str(path)])
    assert "\x1b[" not in capsys.readouterr().out
