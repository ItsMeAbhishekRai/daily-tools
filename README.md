# daily-tools

Small, genuinely useful open-source tools — **one new tool published every day
at 09:00 IST**.

Every tool solves a real annoyance, uses only the Python standard library, ships
with unit tests that run in CI, and is short enough to read in one sitting.

Each one also comes with a **recorded demo** (`docs/demo.gif`) rendered from its
real output - so you can see it working before you install anything. Generate one
for any tool with:

```bash
python _scripts/demo.py tools/linuxhealth
```

<!-- TOOLS:START -->
<!-- TOOLS:END -->

## How the daily publishing works

```
_queue/<nn>-<tool>/     tools waiting for their day, one folder each
_scripts/publish.py     picks the first queued tool, moves it into tools/
.github/workflows/daily-publish.yml   manual fallback - run it from the Actions tab
.github/workflows/tools-ci.yml        tests every tool on Python 3.10 - 3.13
```

The daily run of `publish.py`:

1. takes the first folder in `_queue/` that is not in `tools/` yet
2. moves it to `tools/<name>/`, stamps today's date into its `meta.json`
3. regenerates the tools table above
4. the change is committed and pushed

You can also run it yourself at any time from the Actions tab
("publish (manual)").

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
