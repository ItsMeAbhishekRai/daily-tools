# agent-history

The durable audit history for `ItsMeAbhishekRai/daily-tools`, kept on the
`super-smart-one-history` branch. Nothing here is application code.

- **Branch created:** 2026-12-15T17:49:32Z from `main` @ `ef04d29`
- **First audit:** 2026-12-15, read-only, at `ef04d29`
- **Findings recorded:** 24 (0 Critical, 5 High, 7 Medium, 12 Low as reported)
- **Current state after review:** 24 open (0 Critical, 4 High, 8 Medium, 12 Low)
- **Technical review:** `reviews/2026-12-15-technical-review-ef04d29.md`
- **Publisher investigation:** `reviews/2026-12-15-publisher-investigation-ef04d29.md` (external publisher could not be identified or verified)

## Layout

| Path | Holds |
|---|---|
| `audit-index.json` | every audit run: id, date, mode, commit, counts |
| `repository-profile.json` | stack, structure, pipeline, tool inventory |
| `audits/full-audits/` | the full report and its structured record |
| `audits/tool-audits/` | per-tool audits |
| `audits/security-audits/` | security-only passes |
| `reviews/` | read-only technical reviews of an audit, kept separate from the report they review |
| `findings/open.json` | every unresolved finding, by id |
| `findings/resolved.json` | resolved findings, with verification evidence |
| `findings/recurring.json` | classes that keep returning |
| `improvements/` | proposed and applied changes, plus current recommendations |
| `baselines/` | project health and test results per commit |
| `metadata/` | dependency history, schema version |

## Rules

1. Append, never overwrite. A correction is a new entry referencing the old id.
2. Finding ids (`DT-<yyyymmdd>-<nnn>`) are assigned once and never renumbered.
3. A finding is only `resolved` with the command and output that prove it.
4. Nothing here is a fix. Recording a finding does not close it.
5. This branch is written only with explicit owner approval, and never to `main`.

## Severity note

The 24 findings were recorded with the severities the audit reported. The
read-only review of the same date reassessed two of them without changing the
underlying evidence; both the original and the current severity are kept on
each finding so the record shows the reasoning, not just the conclusion.
