import json
import subprocess
import sys

import pytest

from linuxhealth import cli


def test_human_bytes():
    assert cli.human_bytes(512) == "512 B"
    assert cli.human_bytes(1024) == "1.0 KiB"
    assert cli.human_bytes(1024 ** 3) == "1.0 GiB"


def test_bar_bounds():
    assert cli.bar(0) == "[" + "-" * 20 + "]"
    assert cli.bar(100) == "[" + "#" * 20 + "]"
    assert cli.bar(50).count("#") == 10
    assert cli.bar(-5).count("#") == 0
    assert cli.bar(500).count("#") == 20


def test_human_uptime():
    assert cli.human_uptime(90) == "1m"
    assert cli.human_uptime(3661) == "1h 1m"
    assert cli.human_uptime(90061) == "1d 1h 1m"


def test_version_flag(capsys):
    with pytest.raises(SystemExit) as exc:
        cli.main(["--version"])
    assert exc.value.code == 0


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="needs /proc")
def test_build_report_has_expected_shape():
    report = cli.build_report(top=3)
    for key in ("host", "kernel", "load", "memory", "disk", "top_processes", "failed_units"):
        assert key in report
    assert report["memory"]["total_kb"] > 0
    assert report["disk"]["total"] > 0
    assert len(report["top_processes"]) <= 3


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="needs /proc")
def test_render_text_mentions_the_sections():
    text = cli.render_text(cli.build_report(top=2))
    assert "MEMORY" in text and "DISK" in text
    assert "FAILED SERVICES" in text


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="needs /proc")
def test_cli_json_output_is_valid():
    result = subprocess.run(
        [sys.executable, "-m", "linuxhealth.cli", "--json", "--top", "2"],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert data["tool"] == "linuxhealth"
    assert "memory" in data
