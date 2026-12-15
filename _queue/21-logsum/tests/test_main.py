"""Tests for logsum."""
from __future__ import annotations

import json

import logsum_main as cli

FAILED = 'Jan  2 10:00:01 host sshd[1]: Failed password for root from 203.0.113.7 port 4242 ssh2'
FAILED_INVALID = ('Jan  2 10:00:02 host sshd[1]: Failed password for invalid user admin '
                  'from 203.0.113.7 port 4243 ssh2')
INVALID_USER = 'Jan  2 10:00:03 host sshd[1]: Invalid user oracle from 198.51.100.22 port 4244'
ACCEPTED = 'Jan  2 10:00:04 host sshd[1]: Accepted password for deploy from 192.0.2.55 port 4245 ssh2'
ACCEPTED_AFTER = ('Jan  2 10:00:05 host sshd[1]: Accepted publickey for root '
                  'from 203.0.113.7 port 4246 ssh2')


def test_counts_failures_and_sources():
    report = cli.scan([FAILED, FAILED_INVALID, ACCEPTED])
    assert report["lines"] == 3
    assert report["parsed"] == 3
    assert report["failed"] == 2
    assert report["accepted"] == 1
    assert report["unique_failed_ips"] == 1
    assert report["top_ips"][0] == ("203.0.113.7", 2)


def test_invalid_user_is_counted_separately():
    report = cli.scan([INVALID_USER])
    assert report["parsed"] == 1
    assert report["failed"] == 0
    assert report["invalid_users"][0] == ("oracle", 1)


def test_success_after_failure_is_flagged():
    """The one signal that deserves a human look."""
    report = cli.scan([FAILED, ACCEPTED_AFTER])
    assert len(report["success_after_failure"]) == 1
    entry = report["success_after_failure"][0]
    assert entry["address"] == "203.0.113.7"
    assert entry["user"] == "root"
    assert entry["failed_before"] == 1


def test_a_clean_login_is_not_flagged():
    report = cli.scan([ACCEPTED])
    assert report["success_after_failure"] == []
    assert cli.verdict(report)[0] == "quiet"


def test_threshold_marks_the_log_suspicious():
    lines = [FAILED] * 10
    report = cli.scan(lines)
    state, reasons = cli.verdict(report, 10)
    assert state == "suspicious"
    assert any("failed logins" in reason for reason in reasons)


def test_below_threshold_is_quiet():
    report = cli.scan([FAILED] * 9)
    assert cli.verdict(report, 10)[0] == "quiet"


def test_unparsed_lines_are_counted_not_raised():
    report = cli.scan([FAILED, "this is not an sshd line", ""])
    assert report["lines"] == 2
    assert report["unparsed"] == 1


def test_scan_accepts_an_iterator():
    """The log is streamed, so scan() must work on a generator."""
    report = cli.scan(iter([FAILED, ACCEPTED]))
    assert report["parsed"] == 2


def test_ipv6_addresses_are_not_dropped():
    line = 'Jan  2 10:00:06 host sshd[1]: Failed password for root from 2001:db8::1 port 4247 ssh2'
    report = cli.scan([line])
    assert report["failed"] == 1
    assert report["top_ips"][0][0] == "2001:db8::1"


def test_top_is_respected():
    lines = []
    for index in range(12):
        lines.append('Jan  2 10:00:07 host sshd[1]: Failed password for root from 10.0.0.{0} port 1 ssh2'.format(index))
    report = cli.scan(lines, top=3)
    assert len(report["top_ips"]) == 3


def test_main_reads_a_file(tmp_path, capsys):
    log = tmp_path / "auth.log"
    log.write_text("\n".join([FAILED, FAILED, ACCEPTED_AFTER]) + "\n")
    assert cli.main([str(log)]) == 1
    out = capsys.readouterr().out
    assert "suspicious" in out.lower()
    assert "203.0.113.7" in out


def test_main_json_output(tmp_path, capsys):
    log = tmp_path / "auth.log"
    log.write_text(FAILED + "\n")
    assert cli.main([str(log), "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["tool"] == "logsum"
    assert data["failed"] == 1


def test_main_rejects_bad_arguments(tmp_path, capsys):
    log = tmp_path / "auth.log"
    log.write_text(FAILED + "\n")
    assert cli.main([str(log), "--top", "0"]) == 2
    assert cli.main([str(log), "--threshold", "-1"]) == 2


def test_main_rejects_a_missing_file(capsys):
    assert cli.main(["/nonexistent/auth.log"]) == 2
    assert "logsum:" in capsys.readouterr().err


def test_main_rejects_input_with_no_sshd_lines(tmp_path, capsys):
    log = tmp_path / "other.log"
    log.write_text("GET /index.html 200\n")
    assert cli.main([str(log)]) == 2
    assert "no sshd lines" in capsys.readouterr().err


def test_invalid_user_does_not_create_a_zero_count_source():
    """A rendered demo showed '0 198.51.100.22' - a probe counted as a source."""
    report = cli.scan([FAILED, FAILED_INVALID, INVALID_USER])
    assert report["unique_failed_ips"] == 1
    assert all(count > 0 for _address, count in report["top_ips"])
    assert "198.51.100.22" not in [address for address, _count in report["top_ips"]]


def test_a_probe_only_log_has_no_sources():
    report = cli.scan([INVALID_USER])
    assert report["unique_failed_ips"] == 0
    assert report["top_ips"] == []
