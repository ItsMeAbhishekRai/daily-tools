"""Every tool must ship under a unique import name (DT-20261215-004, -054)."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FOLDERS = sorted(ROOT.glob("tools/*")) + sorted(ROOT.glob("_queue/*"))


def tool_name(folder: Path) -> str:
    return re.sub(r"^\d+[-_]", "", folder.name)


def test_every_tool_has_a_unique_module():
    """Uniqueness across however many tools exist.

    The count used to be hard-coded at 22, so every new candidate turned this
    test red (DT-20270102-001). The floor stays; the equality is against the
    number of tools actually present.
    """
    names = [tool_name(f) for f in FOLDERS if (f / "src" / "main.py").exists()]
    assert len(names) >= 22, "the collection should never shrink below its 22 published tools"
    assert len(set(names)) == len(names), "two tools would install the same module name"
    assert "main" not in names


@pytest.mark.parametrize("folder", [f for f in FOLDERS if (f / "src" / "main.py").exists()],
                         ids=lambda f: f.name)
def test_pyproject_declares_the_unique_module(folder):
    name = tool_name(folder)
    pyproject = (folder / "pyproject.toml").read_text()
    assert 'py-modules = ["{0}_main"]'.format(name) in pyproject or \
           'py-modules = ["{0}_main", "{0}_collect"]'.format(name) in pyproject
    assert '= "{0}_main:main"'.format(name) in pyproject
    assert 'py-modules = ["main"]' not in pyproject
    assert (folder / "src" / "{0}_main.py".format(name)).exists()


@pytest.mark.parametrize("folder", [f for f in FOLDERS if (f / "src" / "main.py").exists()],
                         ids=lambda f: f.name)
def test_main_py_is_only_a_shim(folder):
    """`python src/main.py` must keep working, but main.py must not be installed."""
    name = tool_name(folder)
    shim = (folder / "src" / "main.py").read_text()
    assert "from {0}_main import".format(name) in shim
    assert len(shim.splitlines()) < 25


def test_linuxhealth_ships_its_collect_module():
    """DT-20261215-004: the wheel used to contain main.py only."""
    folder = ROOT / "tools" / "linuxhealth"
    assert (folder / "src" / "linuxhealth_collect.py").exists()
    pyproject = (folder / "pyproject.toml").read_text()
    assert "linuxhealth_collect" in pyproject
