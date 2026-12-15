# Resolution record — dirstat findings

Recorded 2026-12-16 on the improvement branch, as instructed. The audit history
branch (`super-smart-one-history`) has **not** been updated for these four
findings; this file is the record until that write is approved separately.

## Status

| Finding | Severity | Status |
|---|---|---|
| DT-20261215-008 — the headline total is the sum of the displayed rows, not the folder total | Medium | **RESOLVED** |
| DT-20261215-009 — an unreadable folder is reported as `0B` with exit 0 | Medium | **RESOLVED** |
| DT-20261215-015 — `--top` below 1 returns all but the last N entries | Low | **RESOLVED** |
| DT-20261215-016 — `--top 0` prints "nothing readable here" on a full folder | Low | **RESOLVED** |

## Evidence

- **Fix commit:** `7993a17` — merge of `agent-improvement/DT-20261215-008` (`844493e`) into `main`.
- **CI run:** `49627272003` — workflow `tools`, push to `main`, conclusion **success** on Python 3.10, 3.11, 3.12 and 3.13.
- **CodeQL run:** `49627270816` — conclusion **success**.
- **Tests:** `13 passed` in `tools/dirstat` (9 before the fix; 4 regression tests added).

## Verification, re-run against the merged tree

```
$ cd tools/dirstat && python -m pytest -q
13 passed

$ python src/main.py <folder> --top 1
dirstat <folder>  (top 1 of 3 entries, 11.7K total)

$ python src/main.py <folder> --top 3
dirstat <folder>  (top 3 of 3 entries, 11.7K total)     # same total: DT-008

$ python src/main.py <unreadable-folder>; echo $?
0B in 0 entries ... WARNING: 1 item(s) could not be read
1                                                        # DT-009

$ python src/main.py <folder> --top -1; echo $?
2                                                        # DT-015

$ python src/main.py <folder> --top 0; echo $?
2                                                        # DT-016
```

## What each fix changed

- `dir_size()` and `top_entries()` now collect walk and `listdir` errors instead
  of swallowing them, and the header reports the whole-folder total labelled
  `top N of M entries, X total`.
- `main()` rejects `--top` below 1 with exit 2, and returns 1 when items could
  not be read.
- Four regression tests pin all of the above.

## Not claimed

These four findings are closed on `main`. Nothing here says the rest of the
repository is clean: 48 other findings from the same audit are outside this
record, and the packaging finding DT-20261215-054 was fixed by the same merge
but is not recorded here because its own record needs approval.
