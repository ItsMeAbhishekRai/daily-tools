# Publisher investigation — 2026-12-15

**Investigation id:** `publisher-investigation-2026-12-15-ef04d29`
**Applies to audit:** `full-2026-12-15-ef04d29` at `ef04d29`
**Related review:** `review-2026-12-15-ef04d29`
**Kind:** read-only investigation. No finding was fixed, resolved or re-severitied.

This is a separate record. The audit report and the technical review are unchanged.

## Conclusion

**The external scheduled publisher could not be identified or verified from authorised
repository evidence.**

This is **not** a finding that it does not exist. Nothing in this repository names it,
schedules it, configures it, or records an action attributable to it — and an actor
outside this repository leaves nothing here to find. The honest position is that its
existence is unknown.

## The only reference in the repository

`.github/workflows/daily-publish.yml:3-4`

```
# The daily tool is published by a scheduled agent. This workflow is the manual
# fallback: run it from the Actions tab to publish the next queued tool by hand.
```

That is the entire footprint: a comment. No name, no identity, no URL, no configuration.

## Evidence observed

| Observation | Evidence | What it does **not** prove |
|---|---|---|
| The manual publish workflow has never run | `actions/workflows/daily-publish.yml/runs` → `total_count: 0` | That no external publishing process has ever executed. An external actor could publish without triggering this workflow, or commit directly under an ordinary identity. |
| No schedule or cron trigger exists | The only occurrence of "schedule" in `.github/` is the word in that comment; neither workflow has an `on: schedule:` block | That no scheduler exists elsewhere. A scheduler outside GitHub Actions leaves no trace here. |
| CI has run and passed | `tools-ci.yml` → 8 runs, all `push`, all `success`; latest `2026-12-15T15:49:02Z` | Anything about the publish path, which `tools-ci.yml` does not exercise. |
| No bot identity in commit history | All 9 commits authored and committed by `Abhishek Rai`; `3f7feb7` 14:37:37Z → `ef04d29` 15:48:59Z | That an automation did not act. `daily-tools bot` exists only inside the manual workflow's commit step and has never committed; an external actor using an ordinary identity is indistinguishable here. |
| `.github/` holds no other automation | Exactly two files: the two workflows | That no automation exists at organisation or account level. |
| Secrets and variables could not be inspected | `actions/secrets` → 403; `actions/variables` → 403 | That no credential for an external publisher exists. It may exist and be invisible from here. |
| No daily history to observe | Every commit is dated `2026-12-15`, the repository's first day | That the daily cadence never worked. There has been no day to observe. |
| GitHub-managed workflows exist but are unrelated | Workflows: `publish (manual)`, `tools`, `Dependency Graph` (dynamic), `CodeQL` (dynamic) | Nothing about publishing; neither dynamic workflow publishes a tool. |

## Effect on the findings

**DT-20261215-003 — High, still open.** Context added, severity unchanged. The publish
path has never executed in this repository: the manual workflow has zero runs. So the
gap is not a gate that failed but **a gate that has never been exercised**, on a
workflow holding `contents: write`. And because the external publisher is unverified,
no claim can be made about whether a publish has ever run through any path.

**DT-20261215-002 — Medium, still open.** Preserved. Its High variant depends on an
external publisher committing after a failed step. That actor could not be identified
or verified, so Medium stands. It would move to High only with evidence that such an
actor exists *and* commits on failure.

## Limits

- Repository-scoped evidence only: `git clone`, `git ls-remote`, `git`, and GitHub REST
  reads the installed App is permitted.
- No organisation-level, account-level or external service was accessed.
- Secrets and variables return 403 and were not read.
- A scheduler outside GitHub Actions is invisible to every check performed here.
- **Absence of evidence in this repository is not evidence of absence.**
