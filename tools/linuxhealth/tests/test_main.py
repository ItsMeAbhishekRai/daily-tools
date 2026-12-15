import json
import subprocess
import sys

import pytest

import linuxhealth_main as cli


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
        [sys.executable, "src/main.py", "--json", "--top", "2"],
        capture_output=True,
        text=True,
        timeout=60,
    )
    # DT-20261215-005: exit 1 now means "a check could not run", which is honest.
    assert result.returncode in (0, 1), result.stderr
    data = json.loads(result.stdout)
    assert data["tool"] == "linuxhealth"
    assert "memory" in data


import pathlib

import pytest

import collect

MEMINFO = """MemTotal:        8000000 kB
MemFree:          500000 kB
MemAvailable:    3000000 kB
Buffers:          100000 kB
Cached:          1200000 kB
SwapTotal:       2000000 kB
SwapFree:        1500000 kB
HugePages_Total:       0
"""


def test_parse_meminfo_reads_the_expected_keys():
    mem = collect.parse_meminfo(MEMINFO)
    assert mem.total_kb == 8000000
    assert mem.available_kb == 3000000
    assert mem.used_kb == 5000000
    assert mem.swap_total_kb == 2000000
    assert mem.swap_free_kb == 1500000


def test_parse_meminfo_percentages():
    mem = collect.parse_meminfo(MEMINFO)
    assert mem.used_percent == 62.5
    assert mem.swap_used_percent == 25.0


def test_parse_meminfo_ignores_junk_lines():
    mem = collect.parse_meminfo("MemTotal: 1000 kB\nBogus: not-a-number kB\nno colon here\n")
    assert mem.total_kb == 1000
    assert mem.used_kb == 1000


def test_parse_meminfo_without_swap():
    mem = collect.parse_meminfo("MemTotal: 1000 kB\nMemAvailable: 250 kB\n")
    assert mem.swap_total_kb == 0
    assert mem.swap_used_percent == 0.0


@pytest.mark.parametrize("part,whole,expected", [(1, 4, 25.0), (0, 0, 0.0), (3, 3, 100.0)])
def test_percent(part, whole, expected):
    assert collect.percent(part, whole) == expected


def test_parse_loadavg():
    assert collect.parse_loadavg("0.52 0.41 0.30 2/345 6789\n") == (0.52, 0.41, 0.30)


def test_parse_loadavg_rejects_short_input():
    with pytest.raises(ValueError):
        collect.parse_loadavg("0.52")


def test_parse_uptime():
    assert collect.parse_uptime("12345.67 99999.00\n") == 12345.67


def test_read_loadavg_and_uptime_from_files(tmp_path):
    load = tmp_path / "loadavg"
    load.write_text("1.00 2.00 3.00 1/100 4242\n")
    up = tmp_path / "uptime"
    up.write_text("600.5 1200.0\n")
    assert collect.read_loadavg(str(load)) == (1.0, 2.0, 3.0)
    assert collect.read_uptime_seconds(str(up)) == 600.5


def test_disk_usage_on_a_real_path(tmp_path):
    info = collect.disk_usage(str(tmp_path))
    assert info.total > 0
    # used + free can be less than total because of reserved blocks
    assert 0 < info.used <= info.total
    assert 0 < info.free <= info.total
    assert 0.0 <= info.percent <= 100.0


def _fake_process(proc_root: pathlib.Path, pid: int, name: str, rss_pages: int) -> None:
    folder = proc_root / str(pid)
    folder.mkdir()
    (folder / "statm").write_text("1000 {0} 500 10 0 200 0\n".format(rss_pages))
    (folder / "comm").write_text(name + "\n")


def test_top_processes_sorts_by_memory(tmp_path):
    _fake_process(tmp_path, 11, "small", 10)
    _fake_process(tmp_path, 22, "big", 500)
    _fake_process(tmp_path, 33, "medium", 100)
    (tmp_path / "self").mkdir()  # not a pid, must be ignored
    result = collect.top_processes(limit=2, proc_root=str(tmp_path))
    assert [p.name for p in result] == ["big", "medium"]
    assert result[0].pid == 22
    assert result[0].rss_kb > result[1].rss_kb > 0


def test_top_processes_skips_unreadable_entries(tmp_path):
    (tmp_path / "44").mkdir()  # no statm, no comm
    assert collect.top_processes(proc_root=str(tmp_path)) == []


def test_top_processes_zero_limit(tmp_path):
    assert collect.top_processes(limit=0, proc_root=str(tmp_path)) == []


def test_top_processes_missing_proc_root():
    assert collect.top_processes(proc_root="/definitely/not/here") == []


def test_failed_units_never_raises():
    """None means "could not check"; a list means "checked"."""
    result = collect.failed_units()
    assert result is None or isinstance(result, list)


def test_failed_units_is_none_when_systemctl_is_missing(monkeypatch):
    """DT-20261215-005: a missing systemctl must not look like zero failures."""
    import subprocess as sp

    def boom(*args, **kwargs):
        raise OSError("systemctl not found")

    monkeypatch.setattr(collect.subprocess, "run", boom)
    assert collect.failed_units() is None


def test_failed_units_is_none_on_nonzero_exit(monkeypatch):
    class Result:
        returncode = 1
        stdout = ""

    monkeypatch.setattr(collect.subprocess, "run", lambda *a, **k: Result())
    assert collect.failed_units() is None


def test_unavailable_services_render_and_exit_nonzero():
    """DT-20261215-005: a check that could not run must render 'unavailable'.

    The report is built first and then forced into the "could not check" state,
    so this does not depend on what systemd is doing on the machine running it.
    """
    report = cli.build_report(top=1)
    report["failed_units"] = None
    text = cli.render_text(report)
    assert "unavailable" in text
    assert "FAILED SERVICES  none" not in text


def test_real_failures_are_still_listed():
    """The other direction: a real failure must not be swallowed."""
    report = cli.build_report(top=1)
    report["failed_units"] = ["mnt.mount"]
    text = cli.render_text(report)
    assert "FAILED SERVICES (1)" in text
    assert "mnt.mount" in text


def test_main_exits_one_when_the_check_could_not_run(monkeypatch):
    """cli.collect is the module the code actually uses - not the shim."""
    monkeypatch.setattr(cli.collect, "failed_units", lambda: None)
    assert cli.main(["--top", "1"]) == 1


def test_top_must_be_positive():
    assert cli.main(["--top", "0"]) == 2
    assert cli.main(["--top", "-3"]) == 2


def test_path_must_be_a_directory(tmp_path):
    target = tmp_path / "a-file"
    target.write_text("x")
    assert cli.main(["--path", str(target)]) == 2
