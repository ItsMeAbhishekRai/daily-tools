# Resolution record — DT-20261215-054

**Finding:** every tool installed a top-level Python module called `main`, so a
second install silently overwrote the first. `pip uninstall` of one tool could
then remove the other's code.

**Severity:** Medium · **Status:** **RESOLVED**

Recorded 2026-12-16 on an improvement branch. The audit history branch
(`super-smart-one-history`) has **not** been updated for this finding.

## Evidence

| Item | Value |
|---|---|
| Fix commit | `7e5bd1c` — "fix(packaging): give every tool a unique import name and ship every module" |
| Merge into main | `b4e4413` — "merge: bring the 19 verified fixes onto main" |
| `main` at the time of this record | `022f5b4` |
| Wheels built | **21 of 21** |
| Wheels shipping a top-level `main.py` | **none** |
| Module name shared between two wheels | **none** |
| Combined install and import of four tools plus `linuxhealth_collect` | **passed**, all four entry points run |

## What changed

Each tool now keeps its real code in `src/<tool>_main.py`, which is what the
wheel installs and what `pyproject.toml` declares:

```toml
[tool.setuptools]
py-modules = ["<tool>_main"]
```

`src/main.py` remains as a six-line compatibility shim, so `python src/main.py`
and every recorded demo command keep working exactly as before. `linuxhealth`
additionally ships `linuxhealth_collect.py`, with `collect.py` as its shim.

## Verification, run against `main` at `022f5b4`

```
$ for d in tools/*/ _queue/*/; do python -m pip wheel --no-deps -w /tmp/wm "$d"; done
21 wheels built

$ python -c "check every wheel for a top-level main.py"
wheels shipping a top-level main.py: none

$ python -c "compare module names across all wheels"
module names shared across wheels: none

$ python -m venv /tmp/vm
$ /tmp/vm/bin/pip install --no-deps linuxhealth-*.whl dirstat-*.whl subnet-*.whl passaudit-*.whl
$ /tmp/vm/bin/python -c "import linuxhealth_main, dirstat_main, subnet_main, passaudit_main, linuxhealth_collect"
four tools + collect import independently: PASS
no top-level main: PASS

$ /tmp/vm/bin/linuxhealth --version   ->  linuxhealth 0.1.0
$ /tmp/vm/bin/dirstat --version       ->  dirstat 0.1.0
$ /tmp/vm/bin/subnet --version        ->  subnet 0.1.0
$ /tmp/vm/bin/passaudit --version     ->  passaudit 0.1.0
```

Repository-wide suite on the same tree: 311 tool and queue tests, 79 pipeline
tests, 0 failures. GitHub CI on `022f5b4`: run `49628555615`, all five jobs
success.

## Scope of this record

- It closes **DT-20261215-054 only**.
- The other 48 findings from the same audit are **not** changed by this record,
  and their status is exactly as it was.
- DT-20261215-004 (the missing `collect.py` in the linuxhealth wheel) was fixed
  by the same commit; it is not recorded here because it has its own record to
  make.
- No code, workflow or tool was modified by this record. It is documentation.
