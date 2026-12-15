"""Regression tests for the publishing gate (DT-20261215-003, -050, -051, -052)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "_scripts"))

import publish  # noqa: E402


def make_tool(queue_dir: Path, name: str = "01-demo", passing: bool = True) -> Path:
    folder = queue_dir / name
    (folder / "src").mkdir(parents=True)
    (folder / "tests").mkdir(parents=True)
    for rel in publish.REQUIRED:
        if rel in ("src/main.py", "tests/test_main.py", "meta.json"):
            continue
        body = '[project]\nname = "demo"\nversion = "0.1.0"\n' if rel == "pyproject.toml" else "x\n"
        (folder / rel).write_text(body)
    (folder / "src" / "main.py").write_text("def main():\n    return 0\n")
    body = "def test_ok():\n    assert True\n" if passing else "def test_bad():\n    assert False\n"
    (folder / "tests" / "test_main.py").write_text(body)
    (folder / "meta.json").write_text(json.dumps({
        "name": "demo", "description": "a demo tool",
        "category": "Developer Tools", "difficulty": "easy",
    }, indent=2) + "\n")
    return folder


@pytest.fixture()
def repo(tmp_path, monkeypatch):
    queue = tmp_path / "_queue"
    tools = tmp_path / "tools"
    queue.mkdir()
    tools.mkdir()
    readme = tmp_path / "README.md"
    readme.write_text("# t\n\n<!-- TOOLS:START -->\n<!-- TOOLS:END -->\n")
    monkeypatch.setattr(publish, "ROOT", tmp_path)
    monkeypatch.setattr(publish, "QUEUE", queue)
    monkeypatch.setattr(publish, "TOOLS", tools)
    monkeypatch.setattr(publish, "README", readme)
    return tmp_path


def test_validate_only_publishes_nothing(repo, capsys):
    folder = make_tool(repo / "_queue")
    assert publish.main(["--validate-only"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("VALIDATED 01-demo ")
    assert folder.is_dir()
    assert list((repo / "tools").iterdir()) == []


def test_failing_candidate_is_refused(repo):
    folder = make_tool(repo / "_queue", passing=False)
    with pytest.raises(SystemExit) as exc:
        publish.main(["--validate-only"])
    assert "tests fail" in str(exc.value)
    assert folder.is_dir()


def test_no_tests_directory_is_refused(repo):
    folder = make_tool(repo / "_queue")
    (folder / "tests" / "test_main.py").unlink()
    (folder / "tests").rmdir()
    with pytest.raises(SystemExit) as exc:
        publish.main(["--validate-only"])
    assert "no tests/" in str(exc.value)


def test_digest_mismatch_blocks_publish(repo):
    """A candidate edited after validation must not be published."""
    folder = make_tool(repo / "_queue")
    digest = publish.folder_hash(folder)
    (folder / "src" / "main.py").write_text("def main():\n    return 1  # changed\n")
    with pytest.raises(SystemExit) as exc:
        publish.main(["--assume-validated", digest])
    assert "changed since it was validated" in str(exc.value)
    assert folder.is_dir()
    assert not (repo / "tools" / "demo").exists()


def test_matching_digest_publishes_without_rebuilding(repo, monkeypatch):
    folder = make_tool(repo / "_queue")
    digest = publish.folder_hash(folder)

    def no_build(_folder):
        raise AssertionError("the publish job must not run the build backend")

    monkeypatch.setattr(publish, "build_check", no_build)
    assert publish.main(["--assume-validated", digest]) == 0
    assert (repo / "tools" / "demo").is_dir()


def test_folder_hash_ignores_build_artefacts(repo):
    folder = make_tool(repo / "_queue")
    before = publish.folder_hash(folder)
    (folder / "build").mkdir()
    (folder / "build" / "junk.o").write_text("x")
    (folder / "demo.egg-info").mkdir()
    (folder / "demo.egg-info" / "PKG-INFO").write_text("x")
    assert publish.folder_hash(folder) == before


def test_build_runs_outside_the_candidate(repo):
    """DT-20261215-051: the build must not leave artefacts in the queue folder."""
    folder = make_tool(repo / "_queue")
    before = sorted(p.name for p in folder.iterdir())
    try:
        publish.build_check(folder)
    except SystemExit:
        pytest.skip("no network for the build backend in this environment")
    after = sorted(p.name for p in folder.iterdir())
    assert before == after
