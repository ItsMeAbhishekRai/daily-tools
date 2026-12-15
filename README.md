# daily-tools

Small, genuinely useful open-source tools — **one new tool published every day,
automatically**, by GitHub Actions at 09:00 IST.

Every tool solves a real annoyance, uses only the Python standard library, ships
with unit tests that run in CI, and is short enough to read in one sitting.

<!-- TOOLS:START -->
<!-- TOOLS:END -->

## How the daily publishing works

```
_queue/<nn>-<tool>/     tools waiting for their day, one folder each
_scripts/publish.py     picks the first queued tool, moves it into tools/
.github/workflows/daily-publish.yml   runs it every day at 03:30 UTC (09:00 IST)
.github/workflows/tools-ci.yml        tests every tool on Python 3.8 - 3.12
```

Each run of `publish.py`:

1. takes the first folder in `_queue/` that is not in `tools/` yet
2. moves it to `tools/<name>/`, stamps today's date into its `meta.json`
3. regenerates the tools table above
4. the workflow commits and pushes the change

Nothing else is needed — no machine of yours has to be running.

### Adding more tools to the queue

Create `_queue/07-your-tool/` with `meta.json`, the package, `tests/` and a
`README.md`. The next daily run publishes it.

```json
{ "name": "your-tool", "description": "One line.", "language": "Python", "added": "" }
```

## Running a tool

Every folder is self-contained:

```bash
git clone https://github.com/ItsMeAbhishekRai/daily-tools.git
cd daily-tools/tools/dirstat
python -m dirstat.cli --help
```

## License

MIT — see [LICENSE](LICENSE).
