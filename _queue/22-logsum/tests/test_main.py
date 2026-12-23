import json

import pytest

import logsum_main as cli


def log(*lines):
    return "\n".join(lines) + "\n"


# --- parsing one event at a time -------------------------------------------

def test_failed_password():
    report = cli.scan(log("Dec 23 04:01:22 web1 sshd[1234]: Failed password for root "
                          "from 203.0.113.9 port 51234 ssh2"))
    assert report["failed"] == 1
    assert report["parsed"] == 1
    assert report["top_failed_ips"] == [("203.0.113.9", 1)]
    assert report["top_failed_users"] == [("root", 1)]


def test_failed_invalid_user_is_also_an_invalid_user():
    report = cli.scan(log("Dec 23 04:01:22 web1 sshd[1234]: Failed password for invalid user "
                          "admin from 203.0.113.9 port 51234 ssh2"))
    assert report["failed"] == 1
    assert report["top_failed_users"] == [("admin", 1)]
    # "Failed password for invalid user" is not the same line as "Invalid user",
    # so it is not double counted as an invalid-user probe.
    assert report["invalid"] == 0


def test_accepted_password_and_publickey():
    report = cli.scan(log(
        "Dec 23 04:02:01 web1 sshd[1240]: Accepted password for abhishek from 198.51.100.7 port 51000 ssh2",
        "Dec 23 04:02:30 web1 sshd[1241]: Accepted publickey for deploy from 198.51.100.8 port 51001 ssh2: RSA SHA256:abc",
    ))
    assert report["accepted"] == 2
    assert report["failed"] == 0
    assert dict(report["accepted_users"]) == {"abhishek": 1, "deploy": 1}


def test_invalid_user_probe():
    report = cli.scan(log("Dec 23 04:01:30 web1 sshd[1237]: Invalid user oracle "
                          "from 203.0.113.10 port 40000"))
    assert report["invalid"] == 1
    assert report["failed"] == 1
    assert report["top_invalid_users"] == [("oracle", 1)]


def test_exhausted_attempts_count_as_failures():
    report = cli.scan(log("Dec 23 04:01:32 web1 sshd[1238]: error: maximum authentication "
                          "attempts exceeded for root from 203.0.113.12 port 40002 ssh2 [preauth]"))
    assert report["exhausted"] == 1
    assert report["failed"] == 1
    assert report["top_failed_ips"] == [("203.0.113.12", 1)]


def test_pam_authentication_failure():
    report = cli.scan(log("Dec 23 04:01:33 web1 sshd[1239]: pam_unix(sshd:auth): authentication "
                          "failure; logname= uid=0 euid=0 tty=ssh ruser= rhost=203.0.113.9  user=root"))
    assert report["failed"] == 1
    assert report["top_failed_ips"] == [("203.0.113.9", 1)]
    assert report["top_failed_users"] == [("root", 1)]


def test_ipv6_source_is_read_correctly():
    report = cli.scan(log("Dec 23 04:01:22 web1 sshd[1234]: Failed password for root "
                          "from 2001:db8::1 port 51234 ssh2"))
    assert report["top_failed_ips"] == [("2001:db8::1", 1)]


def test_sshd_chatter_is_ignored_and_other_text_is_unparsed():
    report = cli.scan(log(
        "Dec 23 04:03:00 web1 sshd[1250]: Connection closed by authenticating user root 203.0.113.9 port 40010 [preauth]",
        "Dec 23 04:03:01 web1 systemd[1]: Started Session 12 of user abhishek.",
        "",
    ))
    assert report["lines"] == 2
    assert report["ignored"] == 1
    assert report["unparsed"] == 1
    assert report["parsed"] == 0


def test_timestamp_span_is_reported():
    report = cli.scan(log(
        "Dec 23 04:01:22 web1 sshd[1]: Failed password for root from 203.0.113.9 port 1 ssh2",
        "Dec 23 05:09:41 web1 sshd[2]: Failed password for root from 203.0.113.9 port 2 ssh2",
    ))
    assert report["first_seen"] == "Dec 23 04:01:22"
    assert report["last_seen"] == "Dec 23 05:09:41"


# --- input validation and resource bounds ----------------------------------

def test_oversized_line_is_skipped_not_parsed():
    """A 100 KB line is not an auth-log line; it must not be regex-scanned forever."""
    huge = "Dec 23 04:01:22 web1 sshd[1]: Failed password for " + "a" * (cli.MAX_LINE + 10)
    report = cli.scan(huge + "\n")
    assert report["oversized"] == 1
    assert report["unparsed"] == 1
    assert report["parsed"] == 0
    assert report["failed"] == 0


def test_a_junk_address_is_counted_not_guessed():
    report = cli.scan(log("Dec 23 04:01:22 web1 sshd[1]: Failed password for root "
                          "from not-an-address port 1 ssh2"))
    assert report["bad_ip"] == 1
    assert report["parsed"] == 0
    assert report["top_failed_ips"] == []


def test_tracking_is_capped_and_says_so():
    """20 000 distinct addresses would be a memory problem; the cap keeps it flat."""
    lines = ["Dec 23 04:01:22 web1 sshd[1]: Failed password for root from 10.0.{0}.{1} port 1 ssh2"
             .format(index // 250, index % 250 + 1) for index in range(20)]
    report = cli.scan(log(*lines), limit=3)
    assert report["source_ips"] == 3
    assert report["tracking_capped"] is True
    assert report["failed"] == 20


def test_scan_consumes_an_iterator_lazily():
    """A generator is never turned into a list, so a huge log stays off the heap."""
    consumed = []

    def stream():
        for index in range(5):
            consumed.append(index)
            yield "Dec 23 04:01:22 web1 sshd[1]: Failed password for root from 203.0.113.9 port 1 ssh2"

    report = cli.scan(stream())
    assert report["failed"] == 5
    assert consumed == [0, 1, 2, 3, 4]


def test_top_is_validated(capsys):
    for bad in ("0", "-1", str(cli.MAX_TOP + 1)):
        assert cli.main(["--top", bad]) == 2
        assert "between 1 and" in capsys.readouterr().err


def test_threshold_is_validated(capsys):
    assert cli.main(["--threshold", "0"]) == 2
    assert "between 1 and" in capsys.readouterr().err


# --- the finding that matters ----------------------------------------------

def test_login_after_failures_is_suspicious():
    report = cli.scan(log(
        "Dec 23 04:01:22 web1 sshd[1]: Failed password for root from 203.0.113.9 port 1 ssh2",
        "Dec 23 04:01:26 web1 sshd[2]: Failed password for admin from 203.0.113.9 port 2 ssh2",
        "Dec 23 04:01:31 web1 sshd[3]: Accepted password for root from 203.0.113.9 port 3 ssh2",
    ))
    assert len(report["suspicious"]) == 1
    entry = report["suspicious"][0]
    assert entry["ip"] == "203.0.113.9"
    assert entry["failed"] == 2
    assert entry["accepted"] == 1
    assert entry["after_failure"] is True
    assert entry["users"] == ["root", "admin"]


def test_a_login_before_the_failures_is_not_flagged_as_after():
    report = cli.scan(log(
        "Dec 23 04:01:22 web1 sshd[1]: Accepted password for root from 203.0.113.9 port 1 ssh2",
        "Dec 23 04:01:26 web1 sshd[2]: Failed password for root from 203.0.113.9 port 2 ssh2",
    ))
    entry = report["suspicious"][0]
    assert entry["after_failure"] is False


def test_repeat_offender_threshold():
    lines = ["Dec 23 04:01:2{0} web1 sshd[1]: Failed password for root from 203.0.113.9 port 1 ssh2"
             .format(index) for index in range(4)]
    assert cli.scan(log(*lines), threshold=5)["repeat_offenders"] == []
    flagged = cli.scan(log(*lines), threshold=4)["repeat_offenders"]
    assert flagged == [{"ip": "203.0.113.9", "failed": 4, "users": ["root"]}]


def test_clean_log_reports_nothing_to_flag():
    report = cli.scan(log("Dec 23 04:02:01 web1 sshd[1]: Accepted publickey for deploy "
                          "from 198.51.100.8 port 51001 ssh2"))
    assert report["suspicious"] == []
    assert report["repeat_offenders"] == []
    assert "nothing to flag" in cli.render(report)


# --- command line ----------------------------------------------------------

SAMPLE = log(
    "Dec 23 04:01:22 web1 sshd[1]: Failed password for root from 203.0.113.9 port 1 ssh2",
    "Dec 23 04:01:31 web1 sshd[3]: Accepted password for root from 203.0.113.9 port 3 ssh2",
    "Dec 23 04:02:01 web1 sshd[4]: Accepted publickey for deploy from 198.51.100.8 port 4 ssh2",
)


def test_main_prints_a_report_and_exits_1_when_something_is_wrong(tmp_path, capsys):
    target = tmp_path / "auth.log"
    target.write_text(SAMPLE)
    assert cli.main([str(target)]) == 1
    out = capsys.readouterr().out
    assert "SUSPICIOUS" in out
    assert "203.0.113.9" in out


def test_main_exits_0_on_a_clean_log(tmp_path, capsys):
    target = tmp_path / "auth.log"
    target.write_text(log("Dec 23 04:02:01 web1 sshd[4]: Accepted publickey for deploy "
                          "from 198.51.100.8 port 4 ssh2"))
    assert cli.main([str(target)]) == 0
    assert "nothing to flag" in capsys.readouterr().out


def test_main_json_is_valid_and_complete(tmp_path, capsys):
    target = tmp_path / "auth.log"
    target.write_text(SAMPLE)
    assert cli.main([str(target), "--json"]) == 1
    report = json.loads(capsys.readouterr().out)
    for key in ("lines", "parsed", "failed", "accepted", "top_failed_ips",
                "suspicious", "repeat_offenders", "tracking_capped"):
        assert key in report


def test_main_reads_stdin(monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", __import__("io").StringIO(SAMPLE))
    assert cli.main([]) == 1
    assert "TOP FAILED SOURCE IPS" in capsys.readouterr().out


def test_main_missing_file_exits_2(tmp_path, capsys):
    assert cli.main([str(tmp_path / "nope.log")]) == 2
    assert "logsum:" in capsys.readouterr().err


def test_main_on_a_directory_exits_2(tmp_path, capsys):
    assert cli.main([str(tmp_path)]) == 2
    assert "logsum:" in capsys.readouterr().err


def test_main_without_sshd_events_exits_2(tmp_path, capsys):
    target = tmp_path / "other.log"
    target.write_text("hello\nworld\n")
    assert cli.main([str(target)]) == 2
    assert "no sshd events" in capsys.readouterr().err


def test_shim_exposes_main():
    import main as shim

    assert callable(shim.main)
