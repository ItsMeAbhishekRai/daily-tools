"""The daily schedule must not publish the same tool twice (DT-20261215-012)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "_scripts"))

import publish  # noqa: E402


def make_tool(queue_dir: Path, name: str = "01-demo") -> Path:
    folder = queue_dir / name
    (folder / "src").mkdir(parents=True)
    (folder / "tests").mkdir(parents=True)
    for rel in publish.REQUIRED:
        if rel in ("src/main.py", "tests/test_main.py", "meta.json"):
            continue
        body = '[project]\nname = "demo"\nversion = "0.1.0"\n' if rel == "pyproject.toml" else "x\n"
        (folder / rel).write_text(body)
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


def test_second_run_in_the_same_day_is_a_no_op(repo):
    """Two scheduled runs must publish one tool, not two copies."""
    make_tool(repo / "_queue")
    assert publish.main(["--assume-validated", publish.folder_hash(repo / "_queue" / "01-demo")]) == 0
    assert publish.main([]) == 0
    assert [p.name for p in (repo / "tools").iterdir()] == ["demo"]


def test_empty_queue_exits_zero(repo):
    """The schedule runs every day, including days with nothing to publish."""
    assert publish.main([]) == 0
    assert list((repo / "tools").iterdir()) == []
