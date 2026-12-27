"""Compatibility shim.

The real module is ``sitehealth_main``, which is what gets installed and what gives
this tool a unique import name (DT-20261215-054). ``python src/main.py`` and
``python -m main`` keep working exactly as before.
"""
from __future__ import annotations

import sys

from sitehealth_main import *  # noqa: F401,F403
from sitehealth_main import main  # noqa: F401

if __name__ == "__main__":
    sys.exit(main())
