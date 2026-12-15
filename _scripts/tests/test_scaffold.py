"""The generator must not write claims the tools cannot keep (DT-20261215-011,
-018, -019, -020, -021)."""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "_scripts"))

import scaffold  # noqa: E402

SPEC = {
    "name": "demo", "tagline": "a demo", "description": "does a thing",
    "code": "def main():\n    return 0\n",
    "tests": "def test_ok():\n    assert True\n",
}


@pytest.fixture()
def generated(tmp_path):
    out = tmp_path / "_queue" / "21-demo"
    out.mkdir(parents=True)
    scaffold.write_tool(str(out), SPEC)
    return out


def test_platform_table_does_not_claim_untested_platforms(generated):
    readme = (generated / "README.md").read_text()
    assert "| macOS | not tested |" in readme
    assert "| Windows | not tested |" in readme
    assert "supported (PowerShell or cmd)" not in readme


def test_credentials_paragraph_is_honest(generated):
    readme = (generated / "README.md").read_text()
    assert "API keys, if any, are read from the environment" not in readme
    assert "needs no credentials" in readme


def test_install_path_is_the_queue_path(generated):
    readme = (generated / "README.md").read_text()
    assert "cd daily-tools/_queue/21-demo" in readme
    assert "cd daily-tools/tools/demo" not in readme


def test_homepage_is_the_queue_path(generated):
    pyproject = (generated / "pyproject.toml").read_text()
    assert "/tree/main/_queue/21-demo" in pyproject
    assert "/tree/main/tools/demo" not in pyproject


def test_generated_package_uses_a_unique_module(generated):
    pyproject = (generated / "pyproject.toml").read_text()
    assert 'py-modules = ["demo_main"]' in pyproject
    assert 'demo = "demo_main:main"' in pyproject


def test_platform_can_be_set_per_tool(tmp_path):
    out = tmp_path / "_queue" / "22-linux-only"
    out.mkdir(parents=True)
    spec = dict(SPEC, name="linuxonly", linux_only=True)
    scaffold.write_tool(str(out), spec)
    readme = (out / "README.md").read_text()
    assert "| Linux | supported |" in readme
