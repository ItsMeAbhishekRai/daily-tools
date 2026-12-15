# Recommendations as of 2026-12-15

Nothing below has been applied. Every item needs explicit owner approval, and code
changes belong on `agent-improvement/<finding-id>`, never on `main`.

## Order of work

1. **DT-20261215-003** — add a validation step to `daily-publish.yml` before the publish step: resolve
   the candidate with `publish.py --dry-run`, run its pytest suite, run the layout check pre-move, and
   compile/package it. A non-zero exit already skips commit and push, so no other change is needed.
2. **DT-20261215-002** — run `check_layout` on the queue folder before `shutil.move`, making a failed
   publish atomic.
3. **DT-20261215-008 / -009** — dirstat's total and its silent zero-byte permission failures; both must
   be fixed before it publishes.
4. **DT-20261215-001** — replace `shell=True` with argument arrays in `meta.json`, `shell=False` and an
   executable allowlist. `shlex.split` is **not** the fix: it breaks 14 of 54 existing demo strings.
5. **DT-20261215-004** — `py-modules = ["main", "collect"]`, so a non-editable install works.

## Do not do

- Do not patch `scaffold.py` templates ad hoc; the four boilerplate findings share one root cause.
- Do not publish `01-dirstat` before -008 and -009 are fixed.
