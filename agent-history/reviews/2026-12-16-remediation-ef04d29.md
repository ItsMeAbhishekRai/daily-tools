# Remediation report — 2026-12-16

**Base:** `main` @ `ef04d29` · **Mode:** fixes on `agent-improvement/*` branches only
**Counts:** 52 FIXED_PENDING_VERIFICATION · 1 OPEN · 1 RESOLVED · 54 total

Nothing here is merged. `FIXED_PENDING_VERIFICATION` means the fix exists, has
regression tests, and was verified on its branch — not that it is on `main`.

## 1. Branches and commits

| WP | Branch | Commit | Findings |
|---|---|---|---|
| 01 | `agent-improvement/DT-20261215-001` | `33282f7` | 001, 045, 046 |
| 02 | `agent-improvement/DT-20261215-002` | `cbe91a4` | 002, 006 |
| 03 | `agent-improvement/DT-20261215-003` | `179f576` | 003, 007, 050, 051, 052 |
| 04 | `agent-improvement/DT-20261215-004` | `7e5bd1c` | 004, 054 |
| 05 | `agent-improvement/DT-20261215-005` | `cb4a284` | 005, 017 |
| 06 | `agent-improvement/DT-20261215-008` | `844493e` | 008, 009, 015, 016 |
| 07 | `agent-improvement/DT-20261215-010` | `f49721d` | 010, 053 |
| 08 | `agent-improvement/DT-20261215-012` | `e5b4485` | 012 |
| 09 | `agent-improvement/DT-20261215-024` | `bedf651` | 024 |
| 10 | `agent-improvement/DT-20261215-025` | `d099640` | 025, 026 |
| 11 | `agent-improvement/DT-20261215-031` | `29e59f2` | 031, 032, 033, 034 |
| 12 | `agent-improvement/DT-20261215-035` | `55f5fee` | 035 |
| 13 | `agent-improvement/DT-20261215-036` | `e725eae` | 036, 037 |
| 14 | `agent-improvement/DT-20261215-043` | `10454dd` | 043, 044 |
| 15 | `agent-improvement/DT-20261215-048` | `a3befa2` | 048 |
| 16 | `agent-improvement/DT-20261215-027` | `d9b6e72` | 027, 028, 029, 030, 041, 042, 047, 049 |
| 17 | `agent-improvement/DT-20261215-038` | `cc45f7b` | 038, 039, 040 |
| 18 | `agent-improvement/DT-20261215-018` | `04f46a3` | 011, 018, 019, 020, 021, 022 |
| 19 | `agent-improvement/DT-20261215-013` | `178d64d` | 013, 014 |

History: `super-smart-one-history` — `e3b5b9f` (DT-023 resolution + register sync)
and the commit that carries this report.

## 2. Test results

| Suite | Result |
|---|---|
| 21 tool folders on `main` before any change | 262 passed, 0 failed |
| 21 tool folders with every branch merged (integration) | **267 passed, 0 failed** |
| `_scripts/tests` on the integration tree | **71 passed, 0 failed** |
| Workflow YAML, both files | parse; `daily-publish` = validate(read) -> publish(write); `tools-ci` = test + queue(non-blocking) |

## 3. Integration findings — the part that did not go smoothly

Merging all 19 branches into a throwaway `integration-test` branch produced two
defects that git did **not** report as conflicts:

1. **`tools/linuxhealth`** — a real conflict. DT-20261215-004 renamed
   `src/main.py` and `src/collect.py` while DT-20261215-005 edited them. Resolved
   by keeping the shims and re-applying the DT-005 changes to
   `linuxhealth_main.py` and `linuxhealth_collect.py`.
2. **`_scripts/publish.py`** — no textual conflict, but a semantic one:
   DT-20261215-002's atomic move and DT-20261215-003's gate landed side by side,
   and two of DT-002's tests then failed because validation is now mandatory
   before the move. Resolved by pointing those tests at `publish()` directly.
3. **`tools-ci.yml` and `daily-publish.yml`** — silent loss. DT-012 and DT-024
   branch from DT-003, so merging them replaced the newer files with their older,
   pinned copies: the DT-010 queue job and the DT-012 `schedule:` trigger
   disappeared without a conflict. Both files were rebuilt by hand.

**Consequence for the owner:** merge in this order — 001, 002, 003, 004, 005, 006,
007, 010, 025, 031, 035, 036, 043, 048, 027, 038, 018, 013, then 024, then 012 —
and check the two workflow files by eye afterwards. A cleaner alternative is to
rebase 012 and 024 onto 010 instead of onto 003.

## 4. Measured before and after

| Finding | Before | After |
|---|---|---|
| DT-20261215-025 subnet `10.0.0.0/8` | MemoryError after 9.0s | 0.02s, 11.4 MiB |
| DT-20261215-043 logscan, 77 MB log | 218.3 MiB RSS | 11.3 MiB RSS, same output |
| DT-20261215-036 `aaaaaaaaaaaa` | 56.4 bits, "fair" | 4.7 bits, "very weak" |
| DT-20261215-005 linuxhealth, no systemctl | "FAILED SERVICES none", exit 0 | "unavailable", exit 1 |
| DT-20261215-008 dirstat total | 7.8K at `--top 1`, 11.7K at `--top 3` | 11.7K total at both |
| DT-20261215-004 linuxhealth wheel | `main.py` only | `linuxhealth_main.py` + `linuxhealth_collect.py` |
| DT-20261215-054 two tools installed | `import main` returned the second tool | no top-level `main`; distinct modules |

## 5. Publisher scenarios, run in disposable copies

| Scenario | Result |
|---|---|
| Happy path | `published tools/dirstat`, README table updated, no `.incoming` left |
| Duplicate name already in `tools/` | next candidate offered; a second run in the same day is a no-op |
| Empty queue | "queue is empty - nothing to publish", exit 0 |
| Missing `CONTRIBUTING.md` | exit 1, queue intact, `tools/` untouched |
| Missing or incomplete `meta.json` | exit 1, nothing fabricated |
| Failing candidate test | exit 1, queue intact |
| Digest mismatch after validation | refused |
| `os.replace` fails | rollback restores the queue folder |

## 6. Still open

- **DT-20261215-022** — three tools keep a local byte formatter. Each installs as
  a standalone package and cannot share an import, and standardising the
  convention changes visible output in `linuxhealth`, `dirstat` and `dupfind`,
  plus their tests and recorded demos. Left OPEN for an explicit decision.

## 7. Remaining risks

- **The external publisher is still NOT VERIFIED.** No run, log or configuration
  for it exists in this repository. The new `schedule:` trigger is the only
  enforced daily publish; if the external agent also publishes, the duplicate
  guard prevents a second publish of the same tool but cannot constrain what it
  does.
- **Branch protection, CodeQL default setup, secret scanning and Actions token
  permissions return 403** and were not changed. Recommendations only.
- **The fixes are unmerged**, so every finding above is still live on `main`.
- **The cron is enabled on an improvement branch only.** Merging DT-012 to `main`
  activates a daily publish that acts without a human. That is the approved
  behaviour, and it should be merged last, after the gate is on `main`.
- **No Slack notification**; a failure surfaces as a red workflow run and the
  GitHub email that follows it.

## 8. Limitations

Reads: `git` over HTTPS, `gh api` for the action SHAs, the sandbox shell. Not
verified: any Actions run of the new workflows (none was triggered — the branches
are not on `main`), the external publisher, and anything behind the 403s above.
