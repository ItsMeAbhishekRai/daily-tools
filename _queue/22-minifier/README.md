<p align="center"><img src="screenshots/preview.png" alt="minifier demo" width="820"></p>

# minifier

Strip whitespace and comments from HTML and CSS, with a size report.

![demo](screenshots/demo.gif)

## Introduction

A minified stylesheet or page is often a third smaller, and every byte saved is a
byte a visitor does not download. This tool does that one job from the terminal:
it removes comments, collapses needless whitespace and tells you exactly how many
bytes it saved - without a build system, a Node install or an online minifier.

It is careful about the places where whitespace is content. The inside of
`<pre>`, `<textarea>`, `<script>` and `<style>` is copied through untouched, CSS
strings are never rewritten, and `calc(100% - 20px)` keeps the spaces its syntax
requires. Whitespace between inline tags is kept as a single space by default,
because removing it changes how the page renders; `--aggressive` drops it when
you know your markup can take it.

Category: **Developer Tools** &nbsp;|&nbsp; Difficulty: **easy** &nbsp;|&nbsp; Version: **0.1.0**

## Features

- Minifies HTML: removes comments (conditional comments are kept), collapses whitespace in text and inside tags
- Minifies CSS: removes comments, collapses whitespace, drops the last `;` before `}`
- Leaves `<pre>`, `<textarea>`, `<script>`, `<style>` content and CSS strings verbatim
- Size report: original bytes, minified bytes, bytes saved and percent saved
- `-o FILE` writes the result; `--check` exits 1 when the input is not already minified
- `--json` for a pipeline; reads stdin when no file is given
- Refuses to overwrite its own input, refuses input over 10 MB, never touches the network
- Exit codes that mean something: 0 success, 1 `--check` found work to do, 2 bad input

## Screenshots / Demo

`screenshots/demo.gif` is a recording of the real thing: the commands in
`meta.json` are executed, their output captured, and the result played back frame
by frame. If the tool breaks, the demo breaks with it.

The still above is the final frame, saved as `screenshots/preview.png`.

## System Requirements

- Python 3.10 or newer
- No external dependencies - standard library only
- No root or sudo needed

## Installation

```bash
git clone https://github.com/ItsMeAbhishekRai/daily-tools.git
cd daily-tools/_queue/22-minifier
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
minifier --help
```

## Usage

| Command | What it does |
| --- | --- |
| `python src/main.py index.html` | minify the page, print it and the size report |
| `python src/main.py style.css -o style.min.css` | write the minified CSS to a file |
| `python src/main.py index.html --aggressive` | also drop whitespace between tags |
| `python src/main.py index.html --check` | exit 1 if the file is not already minified |
| `cat page.html \| python src/main.py --type html` | read from stdin |

## Command Examples

```bash
python src/main.py index.html
```

Prints the minified page to stdout and the size report to stderr, so
`python src/main.py index.html > index.min.html` stays clean.

```bash
python src/main.py style.css -o style.min.css
```

Writes the exact minified bytes to `style.min.css` and prints the report.

```bash
python src/main.py index.html --check --json
```

For CI: exit code 0 when the file is already minified, 1 when it is not, and a
JSON report on stderr.

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | supported |
| Windows | supported |
| Termux (Android) | supported |

CI runs from the repository root: GitHub only executes workflows stored in
`.github/workflows/` at the root of a repo, so this tool is covered by
[`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow
inside its own folder.

## Troubleshooting

**The page looks different after minifying**

You probably used `--aggressive`, which drops the whitespace between tags. That
space is visible between inline elements such as `<span>` and `<a>`. Run without
it, or keep the space where it matters.

**My `<script>` or `<style>` block was not minified**

By design. Embedded JavaScript and CSS are copied verbatim so this tool can never
break code it does not parse. Minify the `.css` file separately.

**`minifier: refusing to overwrite the input file`**

`-o` pointed at the file being read. Choose a different output path - the tool
never rewrites its input.

**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

- The tool reads only the file (or stdin) you give it and writes only the file you name with `-o`
- It never executes, evaluates or fetches anything in the document: comments and tags are text, not code
- Input is capped at 10 MB and read in one bounded call, so a huge file cannot exhaust memory
- Output is refused when it would overwrite the input file
- No telemetry, no analytics, no tracking
- This tool needs no credentials: it makes no network calls and reads no API keys

## License

MIT - see [LICENSE](LICENSE).

## Author / Credits

Built by [Abhishek Rai](https://github.com/ItsMeAbhishekRai) as part of
[daily-tools](https://github.com/ItsMeAbhishekRai/daily-tools) - one new tool
every day.

Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md) and
[SECURITY.md](SECURITY.md).
