# Technical review — 2026-12-15

**Review id:** `review-2026-12-15-ef04d29`
**Applies to audit:** `full-2026-12-15-ef04d29` at commit `ef04d29` (`ef04d296e2b9554ff0a2ca764dae195ff8983802`)
**Kind:** read-only technical review. No finding was fixed, resolved or closed.

This is a **separate record**. The audit report at
`audits/full-audits/2026-12-15-ef04d29.md` is the historical record and has not been
edited. Where this review changes a conclusion, the change is written here and
reflected in `findings/open.json` as a `severity_original` field on the finding —
the audit's own text still says what it said on the day.

## Severity counts

| | Critical | High | Medium | Low | Total |
|---|---|---|---|---|---|
| As reported in the audit | 0 | 5 | 7 | 12 | 24 |
| After this review | 0 | 4 | 8 | 12 | 24 |

## DT-20261215-002 — `_scripts/publish.py:58` — High → **Medium** (still open)

**Question:** does a failed publish persist into the next GitHub Actions run?

**Answer: no.** The move-before-validate defect is real and was reproduced, but its
damage stays in the local working copy.

- Forced failure in a scratch copy: exit 1, `tools/dirstat is incomplete, missing:
  SECURITY.md`, with `tools/dirstat` present and `_queue/01-dirstat` gone.
- `git status --short` showed unstaged deletions only; nothing was pushed.
- `daily-publish.yml` contains no `if: always()` and no `continue-on-error`.
- Actions skips later steps after a non-zero exit, so the commit/push step at
  lines 28–39 never runs.
- Each job starts with `actions/checkout@v4` (line 19) on a fresh runner, so the
  next run begins from a clean `main`.

**Why Medium:** the stated impact — contaminating the next run — is not reachable
through the in-repo workflow. What remains is bounded: the day's tool does not
ship, the run goes red, the README table stays stale, and a maintainer committing
by hand from that dirty workspace could commit the half-moved state. That is an
integrity risk behind a human action, not an automatic one.

**It would be High if** the external scheduled publisher commits on failure — with
`if: always()`, `|| true`, or from a separate job. That workflow is outside this
repository and could not be verified.

**The fix is unchanged:** run `check_layout` on the queue folder before
`shutil.move`, making a failed publish atomic.

## DT-20261215-001 — `_scripts/demo.py:85,91` — **High** (still open), fix corrected

**Question:** is `shlex.split` with `shell=False` the right fix?

**Answer: no.** `shlex.split` is a tokeniser, not a shell — it passes operators to
`execve` as literal argv words. Measured against every `meta.json` in the
repository: **14 of 54 demo strings break** (5 of 44 `demo`, 9 of 10 `demo_setup`).

| Tool | String | What actually happens |
|---|---|---|
| `_queue/02-hashcheck` | `printf 'release build\n' > app.bin && sha256sum app.bin` | `printf` receives `>`, `app.bin`, `&&`, `sha256sum`; no file created, nothing hashed |
| `_queue/16-dupfind` | `find dupes -type f \| sort` | `find` receives `\|` and `sort` as path arguments |
| `_queue/03-logscan` | `wc -l access.log && head -3 access.log` | `wc` receives `&&`, `head`, `-3` as filenames |
| `_queue/01-dirstat` | `demo_setup` chain | the fixture tree is never built, so later demos run against an empty directory |

Redirection, pipelines, `;`, `$?`, `$VAR`, globbing and `2>/dev/null` all fail the
same way. The demos break **silently** — the GIF renders an error instead of
failing loudly, in a project whose promise is that the GIF shows real output.

### Recommended design

1. **Argument arrays in `meta.json`:** `"demo": [["python", "src/main.py", "--top", "4"]]`.
   A string entry is still accepted but parsed with `shlex.split` *and rejected* if
   it contains a shell metacharacter, so migration is explicit rather than mangled.
2. **`subprocess.run(argv_list, shell=False, ...)`** at `demo.py:85` and `:91`.
3. **Executable allowlist** on `os.path.basename(argv[0])`. This is the real
   control — `shell=False` alone still lets a metadata file invoke `rm -rf /` or
   `curl … | bash` as a single argv.
4. **Replace the shell features in the fixtures** rather than reimplementing a
   shell: redirection → write bytes from Python; pipelines → drop them; `$?` →
   capture `returncode`; `&&` → separate array entries run in order.
5. **Optional escape hatch** `demo_setup_shell` behind an explicit CLI flag, never
   used by CI, so a tool that genuinely needs a shell is a reviewed exception.

Migration cost: 14 strings across 10 candidates, each demo re-rendered and checked.
That makes this a scheduled change on `agent-improvement/DT-20261215-001`, not a
drive-by patch.

## DT-20261215-003 — `tools-ci.yml:30`, `daily-publish.yml:26` — **High** (still open), recommendation corrected

### Order today

1. `daily-publish.yml` triggers on `workflow_dispatch` only (5–6); the scheduled
   path is an external agent, not in this repository.
2. Job `publish`: `actions/checkout@v4` (19), `setup-python@v5` 3.12 (21–23).
3. `run: python _scripts/publish.py` (26) — moves the candidate, stamps
   `meta.json`, rewrites the README table. No `pip install`, no `pytest`, no build
   precedes it; the only check is `check_layout`, after the move.
4. Commit and push (28–39): `git add -A`, commit, push to `main`.
5. Only then `tools-ci.yml` runs, on the push to `main` — after publication. Its
   loop at line 30 covers `tools/*/` only, so the queue is never tested.

### Corrected recommendation

- Insert a **validation step** in `daily-publish.yml` between `setup-python` (23)
  and the publish step (25–26).
- Resolve the candidate as `publish.py` does: `--dry-run` already prints
  `would publish _queue/01-dirstat as tools/dirstat`, so parse it — no new interface.
- Run `python -m pytest -q` in that queue folder.
- Run the layout check against the queue folder **before** the move.
- Run build/package validation: `python -m compileall src` plus `pip install .`
  (or `python -m build` if a build backend is declared).
- A non-zero exit fails the job, and with no `if: always()` the publish and push
  steps are skipped automatically.
- Optionally split into a `validate` job with `needs: validate` on `publish` —
  clearer in the UI, a larger structural edit.
- Extend `tools-ci.yml:30` to `for dir in tools/*/ _queue/*/;` so candidates are
  tested at PR time.
- Keep `concurrency: daily-publish` / `cancel-in-progress: false` (11–13) as is.

`scaffold.py` → `demo.py` → `publish.py` is untouched; no change to `publish.py`'s
interface or to the trigger.

**Open caveat:** the scheduled publisher is outside the repository, so gating
`daily-publish.yml` does not by itself gate the daily publish. Closing this finding
properly needs that agent's definition.

## Limits of this review

- No workflow was dispatched; step-skipping and fresh-checkout are the documented
  defaults, not observed runs.
- The external publisher's commit and failure behaviour is unverified.
- No metadata command was executed; 14/54 comes from tokenising, not running.
- `tools/linuxhealth`'s suite was not re-run in this pass.
