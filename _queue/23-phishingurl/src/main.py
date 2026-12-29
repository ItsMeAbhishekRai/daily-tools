"""Compatibility shim.

The real module is ``phishingurl_main``, which is what gets installed and what
gives this tool a unique import name (DT-20261215-054). ``python src/main.py``
and ``python -m main`` keep working exactly as before.
"""
from __future__ import annotations

import sys

from phishingurl_main import *  # noqa: F401,F403
from phishingurl_main import main  # noqa: F401

if __name__ == "__main__":
    sys.exit(main())
