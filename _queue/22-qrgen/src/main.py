"""Compatibility shim.

The real module is ``qrgen_main``, which is what gets installed and what gives
this tool a unique import name. ``python src/main.py`` and ``python -m main``
keep working exactly as before.
"""
from __future__ import annotations

import sys

from qrgen_main import *  # noqa: F401,F403
from qrgen_main import main  # noqa: F401

if __name__ == "__main__":
    sys.exit(main())
