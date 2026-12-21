# Merge record — pause-schedule, 2026-12-21

**Approved by the owner in conversation.** Merged `agent-improvement/DT-20261216-pause-schedule`
(`be8ca41`) into `main` with `--no-ff`.

| | |
|---|---|
| `main` before | `fdb0f09d502877d1534179744055ecf3aba81003` |
| `main` after | `a158e19ef7d37ba37be1dd38f4c599edf23d8c23` |
| conflicts | 0 |
| files changed | `.github/workflows/daily-publish.yml` |

## Effect

`daily-publish.yml` now triggers on `workflow_dispatch` only. The `schedule: "30 3 * * *"` block is
commented out at lines 11-14 with the instruction to restore it to re-enable. Only a human clicking
**Run workflow** starts a publish.

## Verification

- Both workflow files parse as YAML: `daily-publish.yml` → `on = ['workflow_dispatch']`, `tools-ci.yml` unchanged.
- `python -m pytest -q _scripts/tests` → **81 passed**.
- 13 published tool suites → **194 passed, 0 failed**.
- The manual path still works: `--validate-only` → `VALIDATED 13-jsonfmt 4f4e9ec...`, `--dry-run` → `would publish 13-jsonfmt as tools/jsonfmt`.

Local runs only. No GitHub Actions run of the merged workflow was triggered by this action.

## Effect on findings

**DT-20261215-012 stays closed.** The finding was that the daily promise had no in-repo enforcement.
That was fixed on `main` and observed firing unattended at 2026-12-21T03:37:14Z, publishing `textfmt`
as `fdb0f09`. The owner then chose to disable the schedule. That is a deliberate policy change, not a
regression, and it does not reopen the finding.
