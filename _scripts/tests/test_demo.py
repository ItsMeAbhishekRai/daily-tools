"""Regression tests for demo execution safety (DT-20261215-001, -045, -046).

The demo renderer used to pass meta.json strings to /bin/sh. These tests pin the
replacement: argv arrays only, an executable allowlist, and declarative fixtures.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "_scripts"))

import demo  # noqa: E402

META_FILES = sorted(ROOT.glob("tools/*/meta.json")) + sorted(ROOT.glob("_queue/*/meta.json"))
TOOL_FOLDERS = sorted(
    folder for folder in list(ROOT.glob("tools/*")) + list(ROOT.glob("_queue/*"))
    if (folder / "src" / "main.py").exists()
)


def test_every_meta_json_is_valid():
    """Every tool's meta.json uses arrays and allowed programs.

    The count used to be hard-coded at 22, so every new candidate turned this
    test red (DT-20270102-001). It now checks coverage - one meta.json per tool
    - and that the collection never shrinks below the 22 published tools.
    """
    assert len(META_FILES) >= 22, "the collection lost a tool"
    assert {path.parent for path in META_FILES} == set(TOOL_FOLDERS), \
        "every tool folder must carry a meta.json"
    for path in META_FILES:
        meta = json.loads(path.read_text())
        assert "demo_setup" not in meta, "{0} still has a shell demo_setup".format(path)
        entries = meta["demo"]
        assert isinstance(entries, list) and entries
        for entry in entries:
            if entry == demo.EXIT_MARKER:
                continue
            demo._check_argv(entry, str(path))
        for op in meta.get("demo_fixture", []):
            name = next(iter(op))
            assert name in demo.FIXTURE_OPS, "{0}: bad fixture op {1}".format(path, name)


def test_shell_string_is_rejected(tmp_path):
    with pytest.raises(SystemExit) as exc:
        demo._check_argv("python src/main.py; rm -rf /tmp/x", "test")
    assert "argv array" in str(exc.value)


def test_metacharacter_string_cannot_reach_a_shell(tmp_path):
    """The exact payload from the audit must be refused, not executed."""
    marker = tmp_path / "pwned"
    payload = "python src/main.py && touch {0}".format(marker)
    with pytest.raises(SystemExit):
        demo._check_argv(payload, "test")
    assert not marker.exists()


def test_disallowed_binary_is_refused():
    for argv in (["rm", "-rf", "/"], ["curl", "http://x"], ["bash", "-c", "id"], ["sh"]):
        with pytest.raises(SystemExit) as exc:
            demo._check_argv(argv, "test")
        assert "not an allowed demo program" in str(exc.value)


def test_allowed_binary_is_accepted():
    assert demo._check_argv(["python", "src/main.py", "--help"], "t")[0] == "python"
    assert demo._check_argv(["ls", "photos"], "t") == ["ls", "photos"]


def test_non_string_argv_element_is_refused():
    with pytest.raises(SystemExit):
        demo._check_argv(["python", 3], "t")


def test_fixture_builds_files(tmp_path):
    ops = [
        {"mkdir": ["a/b"]},
        {"write": {"path": "a/b/one.txt", "text": "hello\n"}},
        {"append": {"path": "a/b/one.txt", "text": "more\n"}},
        {"random": {"path": "a/blob.bin", "bytes": 16}},
        {"touch": ["a/empty.txt"]},
    ]
    demo._apply_fixture(str(tmp_path), ops, {})
    assert (tmp_path / "a/b/one.txt").read_text() == "hello\nmore\n"
    assert (tmp_path / "a/blob.bin").stat().st_size == 16
    assert (tmp_path / "a/empty.txt").exists()


def test_unknown_fixture_op_is_refused(tmp_path):
    with pytest.raises(SystemExit) as exc:
        demo._apply_fixture(str(tmp_path), [{"shell": "rm -rf /"}], {})
    assert "not a supported operation" in str(exc.value)


def test_demo_setup_string_is_refused(tmp_path):
    tool = tmp_path / "tool"
    (tool / "src").mkdir(parents=True)
    (tool / "src" / "main.py").write_text("print('hi')\n")
    meta = {"demo": [["python", "src/main.py"]], "demo_setup": "rm -rf /"}
    with pytest.raises(SystemExit) as exc:
        demo.build_script(tool, meta, str(tmp_path / "work"))
    assert "demo_setup" in str(exc.value)


def test_build_script_runs_an_argv_array(tmp_path):
    tool = tmp_path / "tool"
    (tool / "src").mkdir(parents=True)
    (tool / "src" / "main.py").write_text("print('hello from the tool')\n")
    work = tmp_path / "work"
    work.mkdir()
    script = demo.build_script(tool, {"demo": [["python", "src/main.py"]]}, str(work))
    kinds = [k for k, _ in script]
    assert kinds[0] == "cmd"
    assert any("hello from the tool" in text for kind, text in script if kind == "out")


def test_exit_marker_reports_the_last_return_code(tmp_path):
    tool = tmp_path / "tool"
    (tool / "src").mkdir(parents=True)
    (tool / "src" / "main.py").write_text("import sys\nsys.exit(3)\n")
    work = tmp_path / "work"
    work.mkdir()
    script = demo.build_script(
        tool, {"demo": [["python", "src/main.py"], demo.EXIT_MARKER]}, str(work))
    assert any("exit code: 3" in text for kind, text in script if kind == "out")
