## What this changes

<!-- one or two sentences -->

## Which tool or area

<!-- tools/<name>, _queue/<nn>-<name>, _scripts/, .github/workflows/ -->

## Checks

- [ ] `python -m pytest -q` passes in the tool folder I touched
- [ ] `python -m pytest -q _scripts/tests` passes
- [ ] `python _scripts/publish.py --dry-run` still resolves the right candidate
- [ ] No new dependency (or the reason is in the description)
- [ ] No `shell=True`, no `eval`, no credential in the tree
- [ ] Docs match what the tool actually does

## Anything not done

<!-- open risks, follow-ups, or "none" -->
