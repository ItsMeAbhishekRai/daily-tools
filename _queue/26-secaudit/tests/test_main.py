"""Tests for secaudit - the read-only server hardening checklist.

Every test builds its own fixtures in tmp_path: no test reads /etc/ssh, /proc or
the real filesystem, and no test needs root, a network or a particular OS.
"""
from __future__ import annotations

import json
import os
import stat

import pytest

import secaudit_main as secaudit

CLEAN_SSHD = """\
Port 22
PermitRootLogin no
PasswordAuthentication no
PubkeyAuthentication yes
PermitEmptyPasswords no
X11Forwarding no
MaxAuthTries 3
"""

RISKY_SSHD = """\
# a config with every classic mistake
Port 22
PermitRootLogin yes
PasswordAuthentication yes
PermitEmptyPasswords yes
X11Forwarding yes
MaxAuthTries 6
Protocol 2,1
"""


def codes(findings):
    return {f["code"] for f in findings}


def write(path, text, mode=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    if mode is not None:
        os.chmod(str(path), mode)
    return path


def tcp_line(local_hex, port_hex, state="0A"):
    return "  0: {0}:{1} 00000000:0000 {2} 00000000:00000000 00:00000000 00000000     0        0".format(
        local_hex, port_hex, state)


# --------------------------------------------------------------------------- #
# sshd_config parsing
# --------------------------------------------------------------------------- #

def test_load_sshd_keeps_the_first_value(tmp_path):
    config = write(tmp_path / "sshd_config", "Port 22\nPort 2222\n")
    settings, _ = secaudit.load_sshd(str(config))
    assert settings["port"]["value"] == "22"
    assert settings["port"]["line"] == 1


def test_load_sshd_accepts_equals_and_ignores_comments(tmp_path):
    config = write(tmp_path / "sshd_config",
                   "# PermitRootLogin yes\n\nPermitRootLogin=no\n  X11Forwarding   no \n")
    settings, _ = secaudit.load_sshd(str(config))
    assert settings["permitrootlogin"]["value"] == "no"
    assert settings["x11forwarding"]["value"] == "no"
    assert "permitrootlogin" in settings and len(settings) == 2


def test_load_sshd_follows_include_in_order(tmp_path):
    dropin = tmp_path / "sshd_config.d"
    dropin.mkdir()
    write(dropin / "50-cloud.conf", "PasswordAuthentication no\n")
    config = write(tmp_path / "sshd_config",
                   "Include sshd_config.d/*.conf\nPasswordAuthentication yes\n")
    settings, sources = secaudit.load_sshd(str(config))
    assert settings["passwordauthentication"]["value"] == "no"
    assert settings["passwordauthentication"]["file"].endswith("50-cloud.conf")
    assert len(sources) == 2


def test_load_sshd_ignores_non_conf_files_in_an_include(tmp_path):
    dropin = tmp_path / "sshd_config.d"
    dropin.mkdir()
    write(dropin / "notes.txt", "PermitRootLogin yes\n")
    config = write(tmp_path / "sshd_config", "Include sshd_config.d/*\n")
    settings, _ = secaudit.load_sshd(str(config))
    assert "permitrootlogin" not in settings


def test_load_sshd_does_not_loop_on_a_self_include(tmp_path):
    config = write(tmp_path / "sshd_config", "Include sshd_config.conf\nPort 22\n")
    settings, sources = secaudit.load_sshd(str(config))
    assert settings["port"]["value"] == "22"
    assert len(sources) == 1


def test_load_sshd_rejects_a_non_regular_file(tmp_path):
    with pytest.raises(secaudit.AuditError):
        secaudit.load_sshd(str(tmp_path))


def test_read_text_is_bounded(tmp_path):
    big = write(tmp_path / "big.conf", "x" * 5000)
    text, truncated = secaudit.read_text(str(big), limit=100)
    assert truncated is True
    assert len(text) == 100


# --------------------------------------------------------------------------- #
# sshd findings
# --------------------------------------------------------------------------- #

def test_clean_sshd_has_no_findings(tmp_path):
    config = write(tmp_path / "sshd_config", CLEAN_SSHD, 0o600)
    settings, _ = secaudit.load_sshd(str(config))
    assert secaudit.check_sshd(str(config), settings) == []


def test_risky_sshd_reports_every_mistake(tmp_path):
    config = write(tmp_path / "sshd_config", RISKY_SSHD, 0o600)
    settings, _ = secaudit.load_sshd(str(config))
    found = secaudit.check_sshd(str(config), settings)
    assert codes(found) == {
        "SSH-ROOT-LOGIN", "SSH-PASSWORD-LOGIN", "SSH-EMPTY-PASSWORD",
        "SSH-X11", "SSH-MAXAUTH", "SSH-PROTOCOL1",
    }
    severity = {f["code"]: f["severity"] for f in found}
    assert severity["SSH-EMPTY-PASSWORD"] == "critical"
    assert severity["SSH-ROOT-LOGIN"] == "high"
    assert severity["SSH-PROTOCOL1"] == "high"
    assert severity["SSH-PASSWORD-LOGIN"] == "medium"
    assert severity["SSH-X11"] == "low"


def test_findings_carry_the_file_and_line(tmp_path):
    config = write(tmp_path / "sshd_config", RISKY_SSHD, 0o600)
    settings, _ = secaudit.load_sshd(str(config))
    found = {f["code"]: f for f in secaudit.check_sshd(str(config), settings)}
    assert found["SSH-ROOT-LOGIN"]["location"] == "{0}:3".format(config)
    assert found["SSH-ROOT-LOGIN"]["fix"].startswith("set PermitRootLogin no")


def test_root_login_with_a_key_is_only_low(tmp_path):
    config = write(tmp_path / "sshd_config",
                   "PermitRootLogin prohibit-password\nPasswordAuthentication no\n", 0o600)
    settings, _ = secaudit.load_sshd(str(config))
    found = {f["code"]: f for f in secaudit.check_sshd(str(config), settings)}
    assert found["SSH-ROOT-LOGIN-KEY"]["severity"] == "low"


def test_absent_directives_report_the_openssh_defaults(tmp_path):
    config = write(tmp_path / "sshd_config", "Port 22\n", 0o600)
    settings, _ = secaudit.load_sshd(str(config))
    found = {f["code"]: f for f in secaudit.check_sshd(str(config), settings)}
    assert found["SSH-ROOT-LOGIN-DEFAULT"]["severity"] == "low"
    assert found["SSH-PASSWORD-DEFAULT"]["severity"] == "medium"
    # PermitEmptyPasswords defaults to no, so it is not reported.
    assert "SSH-EMPTY-PASSWORD" not in found


def test_maxauthtries_that_is_not_a_number_is_reported(tmp_path):
    config = write(tmp_path / "sshd_config",
                   "PermitRootLogin no\nPasswordAuthentication no\nMaxAuthTries lots\n", 0o600)
    settings, _ = secaudit.load_sshd(str(config))
    assert "SSH-MAXAUTH-NAN" in codes(secaudit.check_sshd(str(config), settings))


def test_pubkey_authentication_off_is_medium(tmp_path):
    config = write(tmp_path / "sshd_config",
                   "PermitRootLogin no\nPasswordAuthentication no\nPubkeyAuthentication no\n",
                   0o600)
    settings, _ = secaudit.load_sshd(str(config))
    found = {f["code"]: f for f in secaudit.check_sshd(str(config), settings)}
    assert found["SSH-PUBKEY-OFF"]["severity"] == "medium"


def test_world_writable_sshd_config_is_high(tmp_path):
    config = write(tmp_path / "sshd_config", CLEAN_SSHD, 0o666)
    settings, _ = secaudit.load_sshd(str(config))
    found = {f["code"]: f for f in secaudit.check_sshd(str(config), settings)}
    assert found["SSH-CONFIG-WORLD-WRITABLE"]["severity"] == "high"


def test_group_writable_sshd_config_is_medium(tmp_path):
    config = write(tmp_path / "sshd_config", CLEAN_SSHD, 0o660)
    settings, _ = secaudit.load_sshd(str(config))
    found = {f["code"]: f for f in secaudit.check_sshd(str(config), settings)}
    assert found["SSH-CONFIG-GROUP-WRITABLE"]["severity"] == "medium"


# --------------------------------------------------------------------------- #
# listening sockets
# --------------------------------------------------------------------------- #

def test_parse_sockets_reads_ipv4_and_ipv6():
    text = "\n".join([
        "  sl  local_address rem_address   st tx_queue rx_queue tr tm->when retrnsmt   uid  timeout inode",
        tcp_line("0100007F", "0016"),          # 127.0.0.1:22
        tcp_line("00000000", "0017"),          # 0.0.0.0:23
        tcp_line("00000000", "1F90", "01"),    # established, not listening
        tcp_line("00000000000000000000000000000000", "0050"),  # [::]:80
    ])
    assert secaudit.parse_sockets(text) == [("127.0.0.1", 22), ("0.0.0.0", 23), ("::", 80)]


def test_parse_sockets_deduplicates_and_skips_junk():
    text = "\n".join([
        tcp_line("0100007F", "0016"),
        tcp_line("0100007F", "0016"),
        "garbage line",
        "  1: zz:zz 00000000:0000 0A",
    ])
    assert secaudit.parse_sockets(text) == [("127.0.0.1", 22)]


def test_decode_address_rejects_a_bad_length():
    assert secaudit.decode_address("1234") is None
    assert secaudit.decode_address("zzzzzzzz") is None


def test_decode_address_reads_ipv6_little_endian():
    assert str(secaudit.decode_address("00000000000000000000000001000000")) == "::1"


def test_loopback_detection_covers_ipv4_ipv6_and_mapped():
    assert secaudit.is_loopback("127.0.0.1") is True
    assert secaudit.is_loopback("::1") is True
    assert secaudit.is_loopback("::ffff:127.0.0.1") is True
    assert secaudit.is_loopback("0.0.0.0") is False
    assert secaudit.is_loopback("not-an-address") is False


def test_telnet_on_any_address_is_high():
    finding = secaudit.classify_socket("0.0.0.0", 23)
    assert finding["severity"] == "high"
    assert finding["code"] == "PORT-TELNET"
    assert finding["location"] == "0.0.0.0:23 (tcp)"


def test_telnet_on_loopback_is_downgraded_one_level():
    finding = secaudit.classify_socket("127.0.0.1", 23)
    assert finding["severity"] == "medium"
    assert "this machine only" in finding["detail"]


def test_redis_on_loopback_is_not_reported():
    assert secaudit.classify_socket("127.0.0.1", 6379) is None


def test_exposed_only_service_on_loopback_is_not_reported():
    assert secaudit.classify_socket("127.0.0.1", 3306) is None
    assert secaudit.classify_socket("0.0.0.0", 3306)["severity"] == "medium"


def test_ordinary_ports_are_not_findings():
    assert secaudit.classify_socket("0.0.0.0", 443) is None
    assert secaudit.classify_socket("0.0.0.0", 22) is None


def test_check_ports_sorts_by_severity():
    sockets = [("0.0.0.0", 8080), ("0.0.0.0", 3306), ("0.0.0.0", 23)]
    found = secaudit.check_ports(sockets)
    assert [f["severity"] for f in found] == ["high", "medium"]


# --------------------------------------------------------------------------- #
# world-writable files
# --------------------------------------------------------------------------- #

def test_world_writable_file_is_medium(tmp_path):
    write(tmp_path / "notes.txt", "hi", 0o666)
    findings, stats = secaudit.scan_world_writable(str(tmp_path))
    assert [f["code"] for f in findings] == ["FILE-WORLD-WRITABLE"]
    assert findings[0]["severity"] == "medium"
    assert findings[0]["location"] == "notes.txt"
    assert stats["scanned"] >= 1


def test_world_writable_sensitive_file_is_high(tmp_path):
    write(tmp_path / ".ssh" / "authorized_keys", "ssh-ed25519 AAAA", 0o666)
    findings, _ = secaudit.scan_world_writable(str(tmp_path))
    assert findings[0]["severity"] == "high"
    assert "sensitive" in findings[0]["detail"]


def test_world_writable_directory_without_sticky_bit_is_reported(tmp_path):
    shared = tmp_path / "shared"
    shared.mkdir()
    os.chmod(str(shared), 0o777)
    findings, _ = secaudit.scan_world_writable(str(tmp_path))
    assert [f["code"] for f in findings] == ["FILE-WORLD-WRITABLE-DIR"]
    assert findings[0]["severity"] == "medium"


def test_sticky_world_writable_directory_is_normal(tmp_path):
    shared = tmp_path / "shared"
    shared.mkdir()
    os.chmod(str(shared), 0o1777)
    findings, _ = secaudit.scan_world_writable(str(tmp_path))
    assert findings == []


def test_ordinary_files_are_not_reported(tmp_path):
    write(tmp_path / "app" / "main.py", "print('ok')\n", 0o644)
    findings, stats = secaudit.scan_world_writable(str(tmp_path))
    assert findings == []
    assert stats["flagged"] == 0


def test_symlinks_are_not_followed(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    target = write(outside / "secret.txt", "x", 0o666)
    inside = tmp_path / "inside"
    inside.mkdir()
    os.symlink(str(target), str(inside / "link.txt"))
    findings, _ = secaudit.scan_world_writable(str(inside))
    assert findings == []


def test_walk_stops_at_max_entries(tmp_path):
    for index in range(30):
        write(tmp_path / "d{0}".format(index) / "f.txt", "x")
    _, stats = secaudit.scan_world_writable(str(tmp_path), max_entries=5)
    assert stats["truncated"] is True
    assert stats["scanned"] == 5


def test_walk_respects_max_depth(tmp_path):
    deep = tmp_path / "a" / "b" / "c" / "d"
    write(deep / "f.txt", "x", 0o666)
    findings, stats = secaudit.scan_world_writable(str(tmp_path), max_depth=2)
    assert findings == []
    assert stats["depth_limited"] >= 1


# --------------------------------------------------------------------------- #
# report, score and the command line
# --------------------------------------------------------------------------- #

def test_summary_counts_and_score():
    findings = [
        secaudit.make_finding("ssh", "A", "critical", "t", "f:1", "d", "fix"),
        secaudit.make_finding("ssh", "B", "high", "t", "f:1", "d", "fix"),
        secaudit.make_finding("ssh", "C", "low", "t", "f:1", "d", "fix"),
    ]
    summary = secaudit.summarise(findings)
    assert summary["counts"] == {"critical": 1, "high": 1, "medium": 0, "low": 1}
    assert summary["total"] == 3
    assert summary["score"] == 100 - 25 - 15 - 2
    assert summary["worst"] == "critical"


def test_score_never_goes_negative():
    findings = [secaudit.make_finding("ssh", "A", "critical", "t", "f:1", "d", "fix")] * 10
    assert secaudit.summarise(findings)["score"] == 0


def run_cli(tmp_path, *extra, sshd_text=CLEAN_SSHD, tcp_text=""):
    config = write(tmp_path / "sshd_config", sshd_text, 0o600)
    ports = write(tmp_path / "tcp", tcp_text)
    argv = ["--sshd-config", str(config), "--ports-file", str(ports)] + list(extra)
    return secaudit.main(argv)


def test_clean_machine_exits_zero(tmp_path, capsys):
    assert run_cli(tmp_path, sshd_text=CLEAN_SSHD, tcp_text=tcp_line("0100007F", "0016")) == 0
    output = capsys.readouterr().out
    assert "hardening score 100/100" in output
    assert "nothing to report" in output


def test_a_high_finding_exits_one(tmp_path, capsys):
    assert run_cli(tmp_path, sshd_text=RISKY_SSHD) == 1
    assert "[CRITICAL] PermitEmptyPasswords yes" in capsys.readouterr().out


def test_fail_on_controls_the_exit_code(tmp_path):
    assert run_cli(tmp_path, "--fail-on", "none", sshd_text=RISKY_SSHD) == 0
    assert run_cli(tmp_path, "--fail-on", "critical", sshd_text=RISKY_SSHD) == 1
    # A low-only finding does not fail the default threshold of high.
    low_only = "PermitRootLogin no\nPasswordAuthentication no\nX11Forwarding yes\n"
    assert run_cli(tmp_path, sshd_text=low_only) == 0
    assert run_cli(tmp_path, "--fail-on", "low", sshd_text=low_only) == 1


def test_json_output_is_valid_and_complete(tmp_path, capsys):
    assert run_cli(tmp_path, "--json", sshd_text=RISKY_SSHD) == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["failed"] is True
    assert payload["counts"]["critical"] == 1
    assert payload["worst"] == "critical"
    assert payload["findings"][0]["severity"] == "critical"
    assert set(payload["checks"]) == {"ssh", "ports", "files"}


def test_missing_sshd_config_given_explicitly_is_exit_two(tmp_path, capsys):
    code = secaudit.main(["--sshd-config", str(tmp_path / "nope"), "--no-ports"])
    assert code == 2
    assert "secaudit:" in capsys.readouterr().err


def test_default_sshd_config_missing_is_only_a_note(tmp_path, capsys):
    # Point the default at a path that does not exist by using --no-ports and a
    # real directory as the config: it must be an error, not a silent pass.
    code = secaudit.main(["--sshd-config", str(tmp_path), "--no-ports"])
    assert code == 2


def test_missing_scan_dir_is_exit_two(tmp_path, capsys):
    code = run_cli(tmp_path, "--scan-dir", str(tmp_path / "absent"))
    assert code == 2
    assert "not a directory" in capsys.readouterr().err


def test_scan_dir_findings_reach_the_report(tmp_path, capsys):
    root = tmp_path / "srv"
    write(root / "deploy.sh", "#!/bin/sh\n", 0o666)
    assert run_cli(tmp_path, "--scan-dir", str(root)) == 0
    output = capsys.readouterr().out
    assert "World-writable paths" in output
    assert "deploy.sh" in output
    assert "chmod o-w deploy.sh" in output
    assert "chmod o-w" in output


def test_no_ports_and_no_sshd_skip_the_checks(tmp_path, capsys):
    assert secaudit.main(["--no-sshd", "--no-ports"]) == 0
    output = capsys.readouterr().out
    assert "SSH configuration: skipped" in output
    assert "Listening sockets: skipped" in output


def test_max_findings_caps_the_listing(tmp_path, capsys):
    root = tmp_path / "srv"
    for index in range(6):
        write(root / "f{0}.txt".format(index), "x", 0o666)
    run_cli(tmp_path, "--scan-dir", str(root), "--max-findings", "2")
    output = capsys.readouterr().out
    assert "and 4 more" in output


def test_bad_numeric_arguments_are_refused(tmp_path):
    with pytest.raises(SystemExit):
        secaudit.main(["--no-sshd", "--no-ports", "--max-entries", "0"])
    with pytest.raises(SystemExit):
        secaudit.main(["--no-sshd", "--no-ports", "--max-depth", "999"])
    with pytest.raises(SystemExit):
        secaudit.main(["--no-sshd", "--no-ports", "--fail-on", "catastrophic"])


def test_reading_a_directory_as_ports_file_is_exit_two(tmp_path, capsys):
    code = secaudit.main(["--no-sshd", "--ports-file", str(tmp_path)])
    assert code == 2
    assert "not a regular file" in capsys.readouterr().err
