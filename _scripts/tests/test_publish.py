"""Tests for the publisher. Regression cover for DT-20261215-002 and -006."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "_scripts"))

import publish  # noqa: E402

REQUIRED = publish.REQUIRED


def make_tool(queue_dir: Path, name: str = "01-demo") -> Path:
    folder = queue_dir / name
    (folder / "src").mkdir(parents=True)
    (folder / "tests").mkdir(parents=True)
    for rel in REQUIRED:
        if rel in ("src/main.py", "tests/test_main.py", "meta.json"):
            continue
        (folder / rel).write_text("x\n")
    (folder / "src" / "main.py").write_text("def main():\n    return 0\n")
    (folder / "tests" / "test_main.py").write_text("def test_ok():\n    assert True\n")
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


def test_happy_path_publishes_and_updates_readme(repo):
    # publish() is reached through validate_candidate on the integrated tree.
    make_tool(repo / "_queue")
    publish.publish(repo / "_queue" / "01-demo", "demo", "2026-12-16")
    publish.update_readme()
    assert (repo / "tools" / "demo").is_dir()
    assert not (repo / "_queue" / "01-demo").exists()
    meta = json.loads((repo / "tools" / "demo" / "meta.json").read_text())
    assert meta["name"] == "demo" and meta["added"]
    assert "demo" in (repo / "README.md").read_text()
    # no temporary directory is left behind
    assert [p.name for p in (repo / "tools").iterdir()] == ["demo"]


def test_missing_required_file_does_not_move(repo):
    folder = make_tool(repo / "_queue")
    (folder / "CONTRIBUTING.md").unlink()
    with pytest.raises(SystemExit) as exc:
        publish.main([])
    assert "incomplete" in str(exc.value)
    assert folder.is_dir(), "the candidate must stay in the queue"
    assert not (repo / "tools" / "demo").exists()
    # and the next dry run still offers the same candidate
    assert publish.next_item()[0] == folder


def test_missing_meta_is_not_fabricated(repo):
    folder = make_tool(repo / "_queue")
    (folder / "meta.json").unlink()
    with pytest.raises(SystemExit) as exc:
        publish.main([])
    assert "meta.json" in str(exc.value)
    assert folder.is_dir()
    assert not (repo / "tools" / "demo").exists()


def test_incomplete_meta_is_refused(repo):
    folder = make_tool(repo / "_queue")
    (folder / "meta.json").write_text(json.dumps({"name": "demo"}) + "\n")
    with pytest.raises(SystemExit) as exc:
        publish.main([])
    assert "missing" in str(exc.value)
    assert folder.is_dir()


def test_invalid_meta_json_is_refused(repo):
    folder = make_tool(repo / "_queue")
    (folder / "meta.json").write_text("{not json\n")
    with pytest.raises(SystemExit):
        publish.main([])
    assert folder.is_dir()


def test_existing_target_refuses(repo):
    """A duplicate publication is refused, and next_item() skips it upstream."""
    folder = make_tool(repo / "_queue")
    (repo / "tools" / "demo").mkdir()
    with pytest.raises(SystemExit) as exc:
        publish.publish(folder, "demo", "2026-12-16")
    assert "already exists" in str(exc.value)
    assert folder.is_dir()
    # the queue-level guard: an already-published name is never offered again
    assert publish.next_item() == (None, None)


def test_dry_run_does_not_move(repo):
    folder = make_tool(repo / "_queue")
    assert publish.main(["--dry-run"]) == 0
    assert folder.is_dir()
    assert not (repo / "tools" / "demo").exists()


def test_empty_queue_is_a_no_op(repo):
    assert publish.main([]) == 0
    assert list((repo / "tools").iterdir()) == []


def test_failed_rename_rolls_back(repo, monkeypatch):
    """If the final step fails, the candidate goes back to the queue."""
    folder = make_tool(repo / "_queue")

    def boom(src, dst):
        raise OSError("simulated")

    monkeypatch.setattr(publish.os, "replace", boom)
    with pytest.raises(OSError):
        publish.publish(folder, "demo", "2026-12-16")
    assert folder.is_dir(), "rollback must restore the queue folder"
    assert not (repo / "tools" / "demo").exists()
