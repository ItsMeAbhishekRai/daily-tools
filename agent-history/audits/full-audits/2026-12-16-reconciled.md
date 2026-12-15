# daily-tools — reconciled read-only audit

**Report id:** `reconcile-2026-12-16-ef04d29` · **Generated:** 2026-12-16 00:01 IST
**Mode:** read-only reconciliation. No branch, commit, push, PR, merge or publish was performed.

| | |
|---|---|
| `main` | `ef04d296e2b9554ff0a2ca764dae195ff8983802` |
| `super-smart-one-history` | `911de169fac2b1eed6c9cddb284c4a559ec3dd4d` |
| `agent-improvement/DT-20261215-003` | `5727b3ecbd3d3c2efd458d19871b0e3f91c7d8f8` |
| Verified via | `git ls-remote --heads origin`, 2026-12-16T00:00 IST |

## 1. Status reconciliation

| Status | Count | Meaning here |
|---|---|---|
| NEW | 30 | recorded 2026-12-15 in the second pass (DT-025..054), not yet reviewed by the owner |
| OPEN | 22 | carried from the first audit, still present, no work started |
| IN_PROGRESS | 1 | DT-003: a fix exists on a branch but is unmerged and does not close the root cause |
| FIXED_PENDING_VERIFICATION | 0 | nothing is merged, so nothing can be in this state |
| RESOLVED | 1 | DT-023, with the command and its output as evidence |
| REOPENED | 0 | none |
| ACCEPTED_RISK | 0 | the owner has accepted no risk in writing |
| **Total** | **54** | |

**Open findings: 53 = NEW 30 + OPEN 22 + IN_PROGRESS 1.**
By severity: 0 Critical, 5 High, 22 Medium, 26 Low.

### Why the count is 53 while the register holds 54

DT-20261215-023 said the `super-smart-one-history` branch did not exist. It now does:
`git ls-remote --heads origin` returns `911de169fac2b1eed6c9cddb284c4a559ec3dd4d refs/heads/super-smart-one-history`,
carrying `audit-index.json`, `findings/open.json`, `baselines/` and two reviews. That is the one
RESOLVED finding, and it is why the register holds 54 entries but 53 open ones. No other finding was
closed, and nothing was closed without a command and its output.

### ID integrity

Range DT-20261215-001 to DT-20261215-054: expected 54, found 54, missing 0, duplicates 0.

## 2. Actions evidence (12 runs, read 2026-12-16)

| Run ID | Timestamp (UTC) | Event | Workflow | Result | Head | Note |
|---|---|---|---|---|---|---|
| 49565253504 | 2026-12-15T14:37:51Z | push | tools | failure | `dc5c44a` | tests (py3.8): version 3.8 not found for Ubuntu 26.04 |
| 49565525753 | 2026-12-15T14:39:09Z | push | tools | success | `3fa77f2` | matrix fixed to 3.10-3.13 |
| 49566200882 | 2026-12-15T14:42:18Z | push | tools | success | `320f03e` |  |
| 49566844302 | 2026-12-15T14:45:18Z | push | tools | success | `abe894e` |  |
| 49571341294 | 2026-12-15T15:06:04Z | push | tools | failure | `8d16b3d` | test_cli_json_output_is_valid: ModuleNotFoundError: No module named 'linuxhealth' |
| 49571625592 | 2026-12-15T15:07:21Z | push | tools | success | `484cb06` | CLI test pointed at src/main.py |
| 49573451716 | 2026-12-15T15:15:39Z | push | tools | success | `bb52bb1` |  |
| 49578629404 | 2026-12-15T15:38:50Z | dynamic | Dependency Graph | success | `bb52bb1` | pip graph update |
| 49579222882 | 2026-12-15T15:41:30Z | dynamic | CodeQL | success | `bb52bb1` | code scanning setup |
| 49580890958 | 2026-12-15T15:49:02Z | push | tools | success | `ef04d29` | current main |
| 49580892664 | 2026-12-15T15:49:03Z | dynamic | CodeQL | success | `ef04d29` | push scan |
| 49580901133 | 2026-12-15T15:49:06Z | dynamic | Dependency Graph | success | `ef04d29` | pip graph update |

Conclusions:

- **tools CI** — 8 runs, 6 green, 2 red, and both red runs were real defects: a Python 3.8 matrix
  entry that the runner does not provide, and a CLI test that invoked `python -m linuxhealth.cli`.
  The gate works, but only on `push`, i.e. after the code is already on `main`.
- **publish (manual)** — 0 runs. `_scripts/publish.py` has never executed in CI, so DT-002, DT-006
  and DT-007 have never met a real runner.
- **CodeQL** — 2 runs, both success, `dynamic/github-code-scanning/codeql`, default setup with no
  workflow file in the repository. Ruleset and alert list return 403, so the result is 'it ran',
  not 'it found nothing'.
- **Dependency Graph** — 2 runs, both success, `dynamic/dependabot/update-graph`. There is no
  `.github/dependabot.yml` (404), so nothing opens update PRs or watches advisories.
- **pull_request** — 0 events, though `tools-ci.yml:6` triggers on it. The PR gate is unproven.
- **schedule** — 0 events in 12 runs and no `schedule:` in either workflow.

## 3. Evidence updates linked to existing findings (no new IDs)

| Finding | What changed | Severity | Status |
|---|---|---|---|
| DT-20261215-003 | 0 publish runs and 0 schedule events confirm the gate has never executed | High, unchanged | IN_PROGRESS |
| DT-20261215-012 | no schedule event in any of the 12 runs | Medium, unchanged | OPEN |
| DT-20261215-024 | every run log carries the Node.js 20 deprecation warning | Low, unchanged | OPEN |
| DT-20261215-007 | still unproven: its workflow has 0 runs | Medium, unchanged | OPEN |

No duplicate finding was created for any of these. Each keeps its original ID, and the new
evidence is attached to it.

## 4. Finding register (54 entries)

### DT-20261215-001 · High · OPEN

- **File:** `_scripts/demo.py:91 (same defect at _scripts/demo.py:85)`
- **Impact:** Any pull request that edits a meta.json gets arbitrary code execution on the machine of whoever runs the demo renderer, including a maintainer.
- **Evidence:** `subprocess.run(command, shell=True, ...)` at `:85` (demo_setup) and `:91` (demo). `_queue/01-dirstat/meta.json` demo_setup is a live `mkdir`/`head` chain; `_queue/02-hashcheck/meta.json` is `printf ... > app.bin && sha256sum app.bin`. The 2026-12-15 technical review measured 14 of 54 demo strings needing shell features.
- **Recommended fix:** Accept argv arrays in meta.json, run with `shell=False`, and allowlist the executable name from `os.path.basename(argv[0])`. `shlex.split` is not the fix: it breaks 14 of 54 strings.

### DT-20261215-002 · Medium · OPEN

- **File:** `_scripts/publish.py:58 (validation at _scripts/publish.py:144)`
- **Impact:** A candidate that fails validation has already been moved into tools/ and out of _queue/, and next_item() then skips it forever: the day's tool never ships.
- **Evidence:** Reproduced: deleted `_queue/01-dirstat/CONTRIBUTING.md` -> `tools/dirstat is incomplete, missing: CONTRIBUTING.md`, rc=1, `_queue/01-dirstat` gone, `tools/dirstat` present, and the next `--dry-run` said `would publish 02-hashcheck`.
- **Recommended fix:** Call `check_layout(folder)` before `shutil.move`, then publish to a temporary name and `os.replace` so the publish is atomic.

### DT-20261215-003 · High · IN_PROGRESS

- **File:** `.github/workflows/tools-ci.yml:30 with .github/workflows/daily-publish.yml:26`
- **Impact:** A tool's tests first run after it is already public on main; a broken tool reaches users before any gate sees it.
- **Evidence:** `tools-ci.yml:30` loops `tools/*/` only; `daily-publish.yml:26` runs publish.py with no pytest step. Actions history (read 2026-12-16): `publish (manual)` = 0 runs, 0 `schedule` events in 12 runs. Fix drafted on `agent-improvement/DT-20261215-003` @ 5727b3e but unmerged and does not cover the external publisher.
- **Recommended fix:** Put the gate inside `_scripts/publish.py`: run the candidate's pytest, `check_layout` and `compileall` before the move, exit non-zero on failure. Adopt the branch workflow gate as a second line.

### DT-20261215-004 · High · OPEN

- **File:** `tools/linuxhealth/pyproject.toml:27`
- **Impact:** `pip install` of the published tool produces a package that cannot start: `import collect` fails.
- **Evidence:** `pip wheel --no-deps .` -> wheel contents are `main.py` + `dist-info/` only; running the entry point gives `ModuleNotFoundError: No module named 'collect'`.
- **Recommended fix:** `py-modules = ["main", "collect"]` at `pyproject.toml:27`, then give each tool unique module names (see DT-20261215-054).

### DT-20261215-005 · High · OPEN

- **File:** `tools/linuxhealth/src/collect.py:179`
- **Impact:** A host where systemd is absent or unreadable is reported as healthy: `FAILED SERVICES none` with exit 0.
- **Evidence:** `failed_units()` returns `[]` on OSError (`:180`) and on a non-zero exit (`:182`). Reproduced on a host without systemctl: `python src/main.py` -> `FAILED SERVICES none`, rc=0.
- **Recommended fix:** Return `None` (not `[]`) when the check could not run, and render `unavailable` with a non-zero exit.

### DT-20261215-006 · Medium · OPEN

- **File:** `_scripts/publish.py:61`
- **Impact:** The publisher writes the meta.json it is about to validate, so a tool with no metadata publishes with an empty README row.
- **Evidence:** Reproduced: deleted `_queue/01-dirstat/meta.json` -> `published tools/dirstat`, rc=0, meta = `{"name": "dirstat", "added": "2026-12-15"}`, README row rendered with an empty description.
- **Recommended fix:** Require meta.json to exist before the move, and validate the keys the README table needs.

### DT-20261215-007 · Medium · OPEN

- **File:** `.github/workflows/daily-publish.yml:32`
- **Impact:** `git add -A` stages the entire workspace while the commit message names only the tool, so unrelated changes ride along under a misleading message.
- **Evidence:** `daily-publish.yml:32`. In a copy, the staged set included 14 ` D _queue/01-dirstat/...` deletions and the half-moved tool. Not proven in CI: the workflow has 0 runs.
- **Recommended fix:** Stage explicit paths: `git add tools/<tool> _queue README.md`.

### DT-20261215-008 · Medium · OPEN

- **File:** `_queue/01-dirstat/src/main.py:66`
- **Impact:** A disk-usage tool prints a total that is not the total: the sum of the displayed entries, presented as the folder's size.
- **Evidence:** Reproduced on one fixture: `--top 1` -> `(7.8K in 1 entries)`, `--top 3` -> `(11.7K in 3 entries)`, same folder.
- **Recommended fix:** Compute the real total with `dir_size(path)` and label the line `top 3 of 12, 17.0K total`.

### DT-20261215-009 · Medium · OPEN

- **File:** `_queue/01-dirstat/src/main.py:24 (and :38)`
- **Impact:** An unreadable folder is reported as 0B with exit 0, so the space looks like it does not exist instead of being unmeasurable.
- **Evidence:** `os.walk(..., onerror=lambda err: None)` at `:24`, `entry_size` returns 0 on OSError at `:38`. Reproduced: `chmod 000` on a folder holding a 4000-byte file -> `(0B in 0 entries)`, rc=0.
- **Recommended fix:** Count skipped entries, print a warning, and exit 1 when anything could not be read.

### DT-20261215-010 · Medium · OPEN

- **File:** `.github/workflows/tools-ci.yml:31`
- **Impact:** A tool with no tests/ directory passes CI silently under a step named 'Test every tool that has tests'.
- **Evidence:** `tools-ci.yml:31` `if [ -d "$dir/tests" ]` with no else branch, so the loop exits 0.
- **Recommended fix:** Add `else echo "::error::$dir has no tests"; fail=1`.

### DT-20261215-011 · Medium · OPEN

- **File:** `tools/linuxhealth/README.md:89 (root cause _scripts/scaffold.py:163)`
- **Impact:** The README claims macOS and Windows support for a tool that cannot start without /proc and systemctl.
- **Evidence:** `tools/linuxhealth/README.md:89-90` claims support; the tool exits 1 with 'this tool needs Linux with /proc mounted'. Same table in all 21 folders, from `scaffold.py:163`.
- **Recommended fix:** Make the platform table a scaffold input and set Linux-only for this tool.

### DT-20261215-012 · Medium · OPEN

- **File:** `README.md:3`
- **Impact:** The daily promise has no in-repo enforcement: if the external publisher stops, nothing fails and nothing notices.
- **Evidence:** No `schedule:`/`cron:` in either workflow; `daily-publish.yml:3-4` says a scheduled agent outside the repository does it. Actions history: 0 `schedule` events in 12 runs.
- **Recommended fix:** Add `schedule: - cron: '30 3 * * *'` (09:00 IST) to a workflow, or state in the README that publishing is manual.

### DT-20261215-013 · Low · OPEN

- **File:** `CONTRIBUTING.md absent at the repository root`
- **Impact:** No single place states the queue -> publish -> CI process, so the 21 per-folder copies drift.
- **Evidence:** `ls -a` at root: no CONTRIBUTING.md; 21 per-folder copies exist.
- **Recommended fix:** Add a root CONTRIBUTING.md that documents the queue, publish.py and the gates.

### DT-20261215-014 · Low · OPEN

- **File:** `SECURITY.md absent at the repository root`
- **Impact:** No private disclosure route, so a researcher reporting the demo.py issue has only a public issue.
- **Evidence:** No SECURITY.md at root; 21 per-tool copies exist.
- **Recommended fix:** Add a root SECURITY.md with a private contact and a response window.

### DT-20261215-015 · Low · OPEN

- **File:** `_queue/01-dirstat/src/main.py:54`
- **Impact:** A negative --top silently returns all but the last N entries.
- **Evidence:** Reproduced: `--top -1` listed 2 of 3 entries and reported `(11.7K in 2 entries)`, rc=0.
- **Recommended fix:** Reject `limit < 1` in main().

### DT-20261215-016 · Low · OPEN

- **File:** `_queue/01-dirstat/src/main.py:70`
- **Impact:** `--top 0` prints 'nothing readable here' for a folder full of files, with exit 0.
- **Evidence:** Reproduced: `(0B in 0 entries)` / `nothing readable here`, rc=0.
- **Recommended fix:** Same validation; or emit a distinct message when the limit is zero.

### DT-20261215-017 · Low · OPEN

- **File:** `tools/linuxhealth/src/main.py:161`
- **Impact:** `--top -3` makes the whole TOP PROCESSES section vanish at exit 0, and `--path` on a file reports the filesystem that contains it.
- **Evidence:** Reproduced both: `--top -3` output jumps from DISK to FAILED SERVICES; `--path /etc/hostname` succeeds, rc=0.
- **Recommended fix:** Validate `top >= 1` and `os.path.isdir(path)`.

### DT-20261215-018 · Low · OPEN

- **File:** `_queue/01-dirstat/docs/usage.md:27 (root cause _scripts/scaffold.py:342)`
- **Impact:** The generated exit-code table promises code 1 for 'ran but reported a problem', which this tool can never return.
- **Evidence:** `grep -n "return 1" _queue/01-dirstat/src/main.py` -> no match; only `return 2` at `:91`.
- **Recommended fix:** Generate the exit-code table from the spec, or fix the template at `scaffold.py:342`.

### DT-20261215-019 · Low · OPEN

- **File:** `_queue/01-dirstat/docs/usage.md:32`
- **Impact:** The docs claim sizes match `du`, which reports allocated blocks, not apparent size.
- **Evidence:** `docs/usage.md:32`. Recorded comparison: a 1-byte file -> `du -sh` 8.0K, `ls -l` 1, apparent 4097.
- **Recommended fix:** Say 'apparent sizes, like `du --apparent-size`'.

### DT-20261215-020 · Low · OPEN

- **File:** `_queue/01-dirstat/README.md:46 (and _queue/01-dirstat/pyproject.toml:23)`
- **Impact:** The documented clone-and-run and Homepage paths point at `tools/dirstat`, which does not exist until publish.
- **Evidence:** `README.md:46` `cd daily-tools/tools/dirstat`; `pyproject.toml:23` Homepage `.../tree/main/tools/dirstat`. Root cause `scaffold.py:137,385`.
- **Recommended fix:** Emit the `_queue/<nn>-<name>` path while the tool is queued.

### DT-20261215-021 · Low · OPEN

- **File:** `_scripts/scaffold.py:183`
- **Impact:** 21 READMEs carry a secrets disclosure that is untrue for tools with no keys and no network calls, training readers to skip the section.
- **Evidence:** `grep -rn "No secrets are stored" --include=README.md` -> 21 matches; root cause `scaffold.py:183`.
- **Recommended fix:** Make the section conditional on the spec declaring credentials.

### DT-20261215-022 · Low · OPEN

- **File:** `tools/linuxhealth/src/main.py:15 and _queue/01-dirstat/src/main.py:9`
- **Impact:** The same byte count renders differently across the collection, and the formatter is re-implemented and re-tested per tool.
- **Evidence:** `human_bytes` emits KiB/MiB at `tools/linuxhealth/src/main.py:15`; `human` emits K/M/G at `_queue/01-dirstat/src/main.py:9` and again at `_queue/16-dupfind/src/main.py:70`.
- **Recommended fix:** One shared helper, one convention, tested once.

### DT-20261215-023 · Low · RESOLVED

- **File:** `super-smart-one-history branch does not exist`
- **Impact:** Was: no improvement memory, so no baseline and no way to separate new defects from recurring ones.
- **Evidence:** `git ls-remote --heads origin` on 2026-12-16 returns `911de169fac2b1eed6c9cddb284c4a559ec3dd4d refs/heads/super-smart-one-history`.
- **Recommended fix:** None needed. Keep appending; never rewrite.

### DT-20261215-024 · Low · OPEN

- **File:** `.github/workflows/tools-ci.yml:26 (action pins at tools-ci.yml:21-22, daily-publish.yml:19-23)`
- **Impact:** Unpinned tooling and mutable action tags can change or break the build with no change here, on a workflow holding `contents: write`.
- **Evidence:** `tools-ci.yml:26` `pip install --upgrade pip pytest`; `actions/checkout@v4` and `actions/setup-python@v5` by tag. Live warning in every run log: 'Node.js 20 is deprecated ... forced to run on Node.js 24: actions/checkout@v4, actions/setup-python@v5'.
- **Recommended fix:** Pin pytest and pin both actions to commit SHAs.

### DT-20261215-025 · High · NEW

- **File:** `_queue/15-subnet/src/main.py:26`
- **Impact:** Subnet calculator crashes on ordinary networks
- **Evidence:** `hosts = list(net.hosts())` materialises every host address. `python src/main.py 10.0.0.0/8` -> MemoryError after 9.0s, rc=1 with a traceback; under a 600MB cap `0.0.0.0/0` fails the same way. Used at :27-28 for first_host/last_host.
- **Recommended fix:** compute first/last arithmetically (network_address+1, broadcast_address-1); never call list() on hosts()

### DT-20261215-026 · Medium · NEW

- **File:** `_queue/15-subnet/src/main.py:45`
- **Impact:** Split() builds the whole subnet list before slicing
- **Evidence:** `[str(subnet) for subnet in net.subnets(...)][:count]` builds every subnet then slices to count. `split('10.0.0.0/8', 8000000)` returned 8,000,000 strings in 17.6s.
- **Recommended fix:** itertools.islice(net.subnets(new_prefix=new_prefix), count)

### DT-20261215-027 · Medium · NEW

- **File:** `_queue/09-emicalc/src/main.py:17`
- **Impact:** Uncaught OverflowError on a large rate
- **Evidence:** `factor = (1 + monthly_rate) ** months` raises. `500000 -r 100000 -m 360` -> OverflowError: (34, 'Numerical result out of range'), traceback, rc=1 instead of a clean message.
- **Recommended fix:** validate rate (0 <= r <= 100) and months (1..1200) in emi()/main(), raise ValueError

### DT-20261215-028 · Low · NEW

- **File:** `_queue/09-emicalc/src/main.py:30`
- **Impact:** No upper bound on --months
- **Evidence:** `500000 -m 3000000` -> rc=0 in 2.5s, printing a 250,000-year loan as valid.
- **Recommended fix:** reject months > 1200

### DT-20261215-029 · Medium · NEW

- **File:** `_queue/08-gstcalc/src/main.py:13`
- **Impact:** NaN accepted, NaN bill printed, exit 0
- **Evidence:** `gstcalc nan` -> `base NaN / gst NaN / total NaN`, rc=0.
- **Recommended fix:** math.isfinite() check on amount and rate in main()

### DT-20261215-030 · Low · NEW

- **File:** `_queue/08-gstcalc/src/main.py:13`
- **Impact:** Infinity crashes money()
- **Evidence:** `gstcalc inf --rate 18` -> decimal.InvalidOperation traceback, rc=1.
- **Recommended fix:** same isfinite() guard

### DT-20261215-031 · Medium · NEW

- **File:** `_queue/05-renamer/src/main.py:41`
- **Impact:** --pattern is not confined to the target folder
- **Evidence:** `renamer /tmp/rt/sub -p '../moved_{n}' --apply` -> rc=0, /tmp/rt/sub empty, /tmp/rt/moved_1..3.txt created. An absolute pattern moves files out entirely.
- **Recommended fix:** reject a computed target that is not a direct child: os.path.dirname(target) must equal the normalised directory; reject os.path.isabs

### DT-20261215-032 · Low · NEW

- **File:** `_queue/05-renamer/src/main.py:17`
- **Impact:** Unbounded format spec in --pattern
- **Evidence:** `-p '{n:>50000000}'` on 3 small files wrote 150,000,123 bytes of plan text, rc=0.
- **Recommended fix:** reject patterns whose formatted name exceeds 255 bytes (NAME_MAX) before building it

### DT-20261215-033 · Medium · NEW

- **File:** `_queue/05-renamer/src/main.py:71`
- **Impact:** Apply() has no error handling and no rollback
- **Evidence:** A directory named `.renamer-a.txt` beside `a.txt` -> uncaught IsADirectoryError traceback. Staging names are hidden, so a failure on a later file leaves earlier files as `.renamer-*` with no rollback and no message.
- **Recommended fix:** wrap both loops in try/except OSError, roll the staged renames back on failure, print a clean error, return 2

### DT-20261215-034 · Low · NEW

- **File:** `_queue/05-renamer/src/main.py:79`
- **Impact:** Undo manifest is documented as reversible but nothing reads it
- **Evidence:** The docstring says the JSON 'you can feed back in to reverse the renames'; no code path reads a manifest and there is no --undo flag. README.md:5 says 'undo file included'.
- **Recommended fix:** either implement --undo <file> or change the docstring and README to 'a record of the renames, for your own use'

### DT-20261215-035 · Medium · NEW

- **File:** `_queue/06-urlcheck/src/main.py:33`
- **Impact:** TypeError traceback on a URL whose response has no status
- **Evidence:** `status = getattr(response,'status',None) or getattr(response,'code',0)` yields None when both exist but are None; `int(status)` at :38 raises. `urlcheck file:///etc/passwd` -> TypeError, traceback, rc=1. One bad line in a URL list kills the whole check.
- **Recommended fix:** status = getattr(response,'status',None) or getattr(response,'code',None); if status is None: return (False,None,...,'no status in the response')

### DT-20261215-036 · Medium · NEW

- **File:** `_queue/14-passaudit/src/main.py:32`
- **Impact:** Entropy model rates twelve identical characters as 56 bits, 'fair'
- **Evidence:** `passaudit aaaaaaaaaaaa` -> verdict fair, 56.4 bits, charset 26. Repetition is listed as an issue but does not change the headline figure. `P@ssw0rd1` -> 59.1 bits, fair.
- **Recommended fix:** cap the score when has_repeat() or has_sequence() is true, and label the number as 'upper bound, assumes random characters'

### DT-20261215-037 · Medium · NEW

- **File:** `_queue/14-passaudit/src/main.py:133`
- **Impact:** The password is passed as an argv positional
- **Evidence:** Any argument is world-readable in /proc/<pid>/cmdline and lands in shell history. Demonstrated: a process started with a secret argument was visible to another shell as `VISIBLE: python3 ... SuperSecret123!`. --stdin exists at :134 but the first documented usage is the argv form.
- **Recommended fix:** make --stdin or a prompt the default and warn when a password arrives on argv

### DT-20261215-038 · Low · NEW

- **File:** `_queue/20-docask/src/main.py:96`
- **Impact:** Negative --top returns all but the last N
- **Evidence:** `-k -1` printed 3 of 4 hits; `-k 0` printed 'no passage in this folder mentions that' with rc=1 on a folder that does contain the phrase.
- **Recommended fix:** reject top < 1 in main()

### DT-20261215-039 · Low · NEW

- **File:** `_queue/20-docask/src/main.py:128 and _queue/19-aitext/src/main.py:74,89`
- **Impact:** AttributeError when a model returns a null response
- **Evidence:** `json.loads(raw.decode())['response'].strip()` raises AttributeError on {"response": null}; the adjacent `except (KeyError, ValueError)` does not catch it, so the tool prints a traceback instead of its own 'returned something unexpected' message.
- **Recommended fix:** add TypeError/AttributeError to the except tuple, or check isinstance(value, str)

### DT-20261215-040 · Low · NEW

- **File:** `_queue/19-aitext/src/main.py:44`
- **Impact:** Silent provider fallback
- **Evidence:** `if base and key` means AI_BASE_URL without AI_API_KEY falls back to local Ollama, so the tool talks to a different endpoint than the one configured, with no warning.
- **Recommended fix:** if base and not key: exit 2 with a message naming the missing variable

### DT-20261215-041 · Low · NEW

- **File:** `_queue/13-jsonfmt/src/main.py:38`
- **Impact:** Unbounded --indent
- **Evidence:** `-i 200000` on an 11-byte input produced 800,020 bytes of output, rc=0.
- **Recommended fix:** clamp indent to 0..16

### DT-20261215-042 · Low · NEW

- **File:** `_queue/04-passgen/src/main.py:126`
- **Impact:** --phrase 0 is silently ignored
- **Evidence:** `if args.phrase:` treats 0 as absent; `--phrase 0` generated a random password (126.4 bits) instead of an error, rc=0. Negative values are rejected correctly.
- **Recommended fix:** use `if args.phrase is not None`

### DT-20261215-043 · Medium · NEW

- **File:** `_queue/03-logscan/src/main.py:107 (same pattern at _queue/12-textfmt/src/main.py:81)`
- **Impact:** The whole input is read into memory
- **Evidence:** A 77MB access log drove the process to 218 MiB RSS, about 2.8x the file size. A multi-gigabyte nginx log exhausts memory - the exact input this tool exists to summarise.
- **Recommended fix:** iterate the file line by line and accumulate counters only

### DT-20261215-044 · Low · NEW

- **File:** `_queue/16-dupfind/src/main.py:26 (same at _queue/20-docask/src/main.py:58)`
- **Impact:** Walk errors are discarded silently
- **Evidence:** `os.walk(..., onerror=lambda err: None)` hides every unreadable directory, so a duplicate finder or document search reports fewer files than exist with no count of what it could not read. Same class as DT-20261215-009.
- **Recommended fix:** collect errors and print a 'could not read N folders' line; exit 1 when any were skipped

### DT-20261215-045 · Medium · NEW

- **File:** `_scripts/demo.py:31`
- **Impact:** The demo renderer is undeclared and never run by CI
- **Evidence:** `from PIL import ...` - Pillow appears in no requirements file and no workflow installs it; `grep -rn demo.py .github/` returns nothing. README.md:69-73 promises 'if the tool breaks, the demo breaks with it', which is unenforced: a stale GIF can show output from a tool version that no longer exists.
- **Recommended fix:** add _scripts/requirements.txt with Pillow, and a CI job that runs demo.py for the published tool and fails on a non-zero exit

### DT-20261215-046 · Low · NEW

- **File:** `_scripts/demo.py:18`
- **Impact:** Docstring names the wrong output folder
- **Evidence:** The docstring says `<tool>/docs/demo.gif` and `<tool>/docs/demo.png`; the code writes screenshots/demo.gif and screenshots/preview.png at :42-48.
- **Recommended fix:** correct the docstring

### DT-20261215-047 · Low · NEW

- **File:** `_queue/18-sitehealth/src/main.py:26`
- **Impact:** A missing status is reported as 200
- **Evidence:** `getattr(response, 'status', 200)` invents a healthy status when the response carries none, so a check that could not determine the status reports ok. Same class as DT-20261215-005 and -009.
- **Recommended fix:** default to None and let verdict() treat None as a problem

### DT-20261215-048 · Medium · NEW

- **File:** `_queue/02-hashcheck/src/main.py:37 (and :42)`
- **Impact:** Unparseable manifest lines are dropped without a word
- **Evidence:** A 3-line manifest with one short digest and one garbage line -> `OK a.bin` / `1 checked, 0 failed`, rc=0. An integrity tool that reports a corrupted or half-written manifest as clean.
- **Recommended fix:** count skipped lines and exit 2 with 'N lines could not be parsed'

### DT-20261215-049 · Low · NEW

- **File:** `_queue/11-datacalc/src/main.py:19`
- **Impact:** NaN plan accepted
- **Evidence:** `--plan nan --days 30` -> `per day nan MB` and `nan hours` for every activity, rc=0. Negative values are rejected at :23.
- **Recommended fix:** math.isfinite() guard in daily_allowance()

### DT-20261215-050 · Medium · NEW

- **File:** `.github/workflows/daily-publish.yml:67 (branch agent-improvement/DT-20261215-003)`
- **Impact:** The new gate executes the candidate's build backend on a write-enabled runner
- **Evidence:** `python -m pip install --no-deps "$SRC"` builds the candidate, which runs its build backend. Verified: the install printed 'Successfully built dirstat' and the source pyproject declares build-backend = 'setuptools.build_meta' (_queue/01-dirstat/pyproject.toml:3). A merged queue tool carrying a malicious setup.py therefore executes inside the job that holds `contents: write` (daily-publish.yml:8-9).
- **Recommended fix:** split into two jobs: validate with `permissions: contents: read`, then publish in a second job gated on the first; or drop the pip install and validate metadata with tomllib + a file-existence check instead of building

### DT-20261215-051 · Low · NEW

- **File:** `.github/workflows/daily-publish.yml:67 (branch agent-improvement/DT-20261215-003)`
- **Impact:** The gate leaves build artifacts inside the folder that is then published
- **Evidence:** After the install, `_queue/01-dirstat/build/` existed in the tree; publish.py then moves the whole folder, so `tools/dirstat/build/` ships on the runner. Gitignored (build/, *.egg-info/ in .gitignore:4-5), so not committed today - one .gitignore change away from being staged by `git add -A` at :79.
- **Recommended fix:** install from a copy, or add `rm -rf "$SRC/build" "$SRC"/*.egg-info` after the install

### DT-20261215-052 · Medium · NEW

- **File:** `.github/workflows/daily-publish.yml:5-6 (branch agent-improvement/DT-20261215-003)`
- **Impact:** The DT-003 gate protects only the manual fallback path
- **Evidence:** The workflow is `workflow_dispatch` only (`grep -n schedule|cron` on the branch finds only the comment at :3) and its own header says the daily tool is published by a scheduled agent outside the repository. The documented local path `python _scripts/publish.py` (README.md:89-91) is also ungated, because publish.py itself still has no test step. The root cause of DT-20261215-003 is therefore untouched on the path that actually publishes daily.
- **Recommended fix:** put the gate inside publish.py (tests + layout + compileall before the move), which covers the workflow, the local command and any external caller in one place

### DT-20261215-053 · Low · NEW

- **File:** `.github/workflows/tools-ci.yml:31-32 (branch agent-improvement/DT-20261215-003)`
- **Impact:** Queue tests now gate every push and PR
- **Evidence:** `for dir in tools/*/ _queue/*/` runs on push to main and on every PR, so one half-written candidate in _queue/ turns the whole build red for unrelated work. Measured: one full pass over 21 folders took 8.5s, exit 0. The step also still silently skips a tool with no tests/ directory (`if [ -d "$dir/tests" ]` at :32), so DT-20261215-010 is unchanged.
- **Recommended fix:** keep the queue in CI but as a non-blocking job (`continue-on-error` on a separate job), and make a missing tests/ directory fail (see DT-20261215-010)

### DT-20261215-054 · Medium · NEW

- **File:** `tools/linuxhealth/pyproject.toml:27 (all 21 tools: grep -rl 'py-modules = \["main"\]' --include=pyproject.toml . -> 21)`
- **Impact:** Every tool installs a top-level module called main, so two tools collide
- **Evidence:** Installed _queue/01-dirstat then _queue/02-hashcheck into the same environment: `import main` then returned 'hashcheck - create and verify sha256 checksum manifests'. The second install silently overwrote the first tool's main.py, and uninstalling either package removes the shared file. The published tool has the same defect and it is the same line as DT-20261215-004.
- **Recommended fix:** give each tool a unique module name (dirstat_main.py, hashcheck_main.py) and update the entry point at :20, or ship a package directory per tool ([tool.setuptools.packages.find])

## 5. Limits

Reads used: `git ls-remote`, `git fetch`, `git log`, `gh run list`, `gh run view --log-failed`,
`gh api actions/workflows`, and the sandbox shell. Returned 403 and therefore **unknown, not
absent**: `branches/main/protection`, `code-scanning/default-setup`, `code-scanning/alerts`,
`dependabot/alerts`, `actions/permissions`, `actions/secrets`. No Actions run was triggered by this
audit. The repository has not changed since `ef04d29`, so every finding in the register still
describes the current tree.
