"""Scaffold a tool folder to the project's standard layout.

Every tool in daily-tools has the same shape, so adding one is a matter of
writing the code, the tests and a spec dict - this module writes the rest.

Layout produced:

    <tool>/
    ├── src/main.py              the tool (extra modules allowed next to it)
    ├── tests/test_main.py       tests, run with pytest
    ├── tests/conftest.py        puts src/ on sys.path
    ├── docs/usage.md            longer usage notes
    ├── screenshots/preview.png  still of the demo (rendered by demo.py)
    ├── screenshots/demo.gif     animated demo (rendered by demo.py)
    ├── README.md                every section a repo reader expects
    ├── LICENSE                  MIT
    ├── CHANGELOG.md
    ├── CONTRIBUTING.md
    ├── SECURITY.md
    ├── requirements.txt
    ├── pyproject.toml
    ├── .gitignore
    └── meta.json                name, category, difficulty, demo commands

Usage from a build script:

    from scaffold import write_tool
    write_tool(pathlib.Path("_queue/07-agecalc"), spec)
"""
from __future__ import annotations

import json
import pathlib
import textwrap

LICENSE_TEXT = """MIT License

Copyright (c) 2026 Abhishek Rai

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""

GITIGNORE = """__pycache__/
*.py[cod]
*.egg-info/
build/
dist/
.pytest_cache/
.venv/
venv/
.env
"""

CONFTEST = '''import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
'''

CI_NOTE = (
    "CI runs from the repository root: GitHub only executes workflows stored in "
    "`.github/workflows/` at the root of a repo, so this tool is covered by "
    "[`tools-ci.yml`](../../.github/workflows/tools-ci.yml) instead of a workflow "
    "inside its own folder."
)


def _bullets(items, empty="None - the tool uses only the Python standard library."):
    if not items:
        return "- " + empty
    return "\n".join("- {0}".format(item) for item in items)


def readme(spec: dict) -> str:
    name = spec["name"]
    usage_rows = "\n".join(
        "| `{0}` | {1} |".format(cmd, desc) for cmd, desc in spec.get("usage", [])
    )
    examples = "\n\n".join(
        "```bash\n{0}\n```\n\n{1}".format(cmd, note) for cmd, note in spec.get("examples", [])
    )
    troubleshooting = "\n".join(
        "**{0}**\n\n{1}\n".format(problem, fix) for problem, fix in spec.get("troubleshooting", [])
    )
    return """<p align="center"><img src="screenshots/preview.png" alt="{name} demo" width="820"></p>

# {name}

{tagline}

![demo](screenshots/demo.gif)

## Introduction

{description}

Category: **{category}** &nbsp;|&nbsp; Difficulty: **{difficulty}** &nbsp;|&nbsp; Version: **{version}**

## Features

{features}

## Screenshots / Demo

`screenshots/demo.gif` is a recording of the real thing: the commands in
`meta.json` are executed, their output captured, and the result played back frame
by frame. If the tool breaks, the demo breaks with it.

The still above is the final frame, saved as `screenshots/preview.png`.

## System Requirements

- Python {python}
- {deps}
- No root or sudo needed

## Installation

```bash
git clone https://github.com/ItsMeAbhishekRai/daily-tools.git
cd daily-tools/{location}
python src/main.py --help
```

Or install it as a command:

```bash
pip install -e .
{name} --help
```

## Usage

| Command | What it does |
| --- | --- |
{usage_rows}

## Command Examples

{examples}

## Supported Operating Systems

| OS | Status |
| --- | --- |
| Linux | supported |
| macOS | {macos} |
| Windows | {windows} |
| Termux (Android) | supported |

{ci_note}

## Troubleshooting

{troubleshooting}
**Tests fail on import**

Run pytest from inside the tool folder - `tests/conftest.py` adds `src/` to the
path. From the repository root, use the CI workflow instead.

## Security & Privacy

{security}
- The tool never sends your data anywhere unless the description above says it
  talks to the network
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
""".format(
        name=name,
        tagline=spec["tagline"],
        description=textwrap.dedent(spec["description"]).strip(),
        category=spec.get("category", "Developer Tools"),
        difficulty=spec.get("difficulty", "easy"),
        version=spec.get("version", "0.1.0"),
        features=_bullets(spec.get("features", [])),
        python=spec.get("python", "3.10 or newer"),
        deps=spec.get("deps", "No external dependencies - standard library only"),
        usage_rows=usage_rows or "| `python src/main.py --help` | show every option |",
        examples=examples or "```bash\npython src/main.py --help\n```",
        ci_note=CI_NOTE,
        location=spec.get("location", "_queue/" + name),
        macos=spec.get("macos", "not tested"),
        windows=spec.get("windows", "not tested"),
        troubleshooting=troubleshooting,
        security=_bullets(
            spec.get("security", []),
            "The tool reads only the files and URLs you give it, and writes only where you ask.",
        ),
    )


def contributing(spec: dict) -> str:
    return """# Contributing to {name}

Thanks for wanting to help. This tool is small on purpose: the whole thing is
`src/main.py`, so read it before you change it.

## Setup

```bash
git clone https://github.com/ItsMeAbhishekRai/daily-tools.git
cd daily-tools/{location}
pip install -e ".[dev]"
```

## Running the tests

```bash
pytest -q
```

## What a good pull request looks like

1. One change per pull request, described in the title
2. A test for anything that can break - the tests live in `tests/`
3. `pytest -q` green before you push
4. No new dependency unless there is no reasonable way to avoid it
5. An entry under `## Unreleased` in [CHANGELOG.md](CHANGELOG.md)

## Code style

- Python 3.10+, standard library first
- functions do one thing and have a docstring saying what
- no `print` inside library functions - return data, let `main()` print it
- error messages start with `{name}:` and go to stderr

## Reporting a bug

Open an issue with the command you ran, the output you got, and what you
expected. If the output contains anything private, cut it out first.

## Security issues

Do not open a public issue - see [SECURITY.md](SECURITY.md).
""".format(name=spec["name"], location=spec.get("location", "_queue/" + spec["name"]))


def security(spec: dict) -> str:
    return """# Security Policy

## Supported versions

The latest release on the `main` branch is supported. This is a small tool and
older versions do not get backported fixes.

## Reporting a vulnerability

Please **do not** open a public issue for a security problem.

1. Open a private report through GitHub: the **Security** tab of
   [daily-tools](https://github.com/ItsMeAbhishekRai/daily-tools) ->
   **Report a vulnerability**
2. Include the version, the command you ran, and what an attacker could do with it

You can expect an answer within a few days. Once a fix is out, you are credited
in [CHANGELOG.md](CHANGELOG.md) unless you prefer otherwise.

## What this tool does with your data

{data}

## Scope

In scope: anything that lets this tool read, change or send data it should not.
Out of scope: problems that need an already-compromised machine, and issues in
third-party services the tool talks to.
""".format(
        data=_bullets(
            spec.get("security", []),
            "It reads only the input you give it and writes only the output you ask for.",
        )
    )


def changelog(spec: dict) -> str:
    version = spec.get("version", "0.1.0")
    changes = "\n".join("- {0}".format(item) for item in spec.get("features", []))
    return """# Changelog

All notable changes to {name} are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## Unreleased

Nothing yet.

## [{version}] - {date}

### Added

{changes}
""".format(
        name=spec["name"], version=version, date=spec.get("added") or "2026-12-15", changes=changes
    )


def usage_doc(spec: dict) -> str:
    rows = "\n".join(
        "### `{0}`\n\n{1}\n".format(cmd, desc) for cmd, desc in spec.get("usage", [])
    )
    return """# {name} - usage

{tagline}

## Quick start

```bash
python src/main.py --help
```

## Options

{rows}

## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

{notes}
""".format(
        name=spec["name"],
        tagline=spec["tagline"],
        rows=rows or "Run `--help` for the full list.",
        notes=_bullets(spec.get("notes", [])),
    )


def pyproject(spec: dict) -> str:
    name = spec["name"]
    return """[build-system]
requires = ["setuptools>=61"]
build-backend = "setuptools.build_meta"

[project]
name = "{name}"
version = "{version}"
description = "{tagline}"
readme = "README.md"
requires-python = ">=3.10"
license = {{ text = "MIT" }}
authors = [{{ name = "Abhishek Rai" }}]
keywords = [{keywords}]
dependencies = []

[project.optional-dependencies]
dev = ["pytest>=7"]

[project.scripts]
{name} = "{name}_main:main"

[project.urls]
Homepage = "https://github.com/ItsMeAbhishekRai/daily-tools/tree/main/{location}"

[tool.setuptools]
package-dir = {{ "" = "src" }}
py-modules = [{modules}]
""".format(
        name=name,
        version=spec.get("version", "0.1.0"),
        tagline=spec["tagline"],
        keywords=", ".join('"{0}"'.format(word) for word in spec.get("keywords", [name])),
        modules=", ".join('"{0}"'.format(module) for module in spec.get("modules", [name + "_main"])),
        location=spec.get("location", "_queue/" + name),
    )


def requirements(spec: dict) -> str:
    lines = ["# {0} needs no external packages - it runs on the Python standard library.".format(spec["name"])]
    lines.append("# Runtime dependencies: none.")
    if spec.get("extra_requirements"):
        lines.append("")
        lines.extend(spec["extra_requirements"])
    return "\n".join(lines) + "\n"


def meta(spec: dict) -> str:
    data = {
        "name": spec["name"],
        "description": spec["tagline"],
        "category": spec.get("category", "Developer Tools"),
        "difficulty": spec.get("difficulty", "easy"),
        "language": "Python",
        "added": spec.get("added", ""),
        "demo": spec.get("demo", []),
    }
    if spec.get("demo_setup"):
        data["demo_setup"] = spec["demo_setup"]
    return json.dumps(data, indent=2) + "\n"


def _location(folder: pathlib.Path) -> str:
    """The repo-relative location, so generated docs point at the real path."""
    parts = pathlib.Path(folder).parts
    for index, part in enumerate(parts):
        if part in ("_queue", "tools"):
            return "/".join(parts[index:])
    return str(folder).replace("\\", "/")


def write_tool(folder: pathlib.Path, spec: dict) -> list:
    """Write every file for one tool. Returns the paths written."""
    folder = pathlib.Path(folder)
    spec = dict(spec)
    spec.setdefault("location", _location(folder))
    files = {
        "src/main.py": spec["code"],
        "tests/test_main.py": spec["tests"],
        "tests/conftest.py": CONFTEST,
        "docs/usage.md": usage_doc(spec),
        "README.md": readme(spec),
        "LICENSE": LICENSE_TEXT,
        "CHANGELOG.md": changelog(spec),
        "CONTRIBUTING.md": contributing(spec),
        "SECURITY.md": security(spec),
        "requirements.txt": requirements(spec),
        "pyproject.toml": pyproject(spec),
        ".gitignore": GITIGNORE,
        "meta.json": meta(spec),
    }
    for module in spec.get("extra_modules", {}):
        files["src/{0}.py".format(module)] = spec["extra_modules"][module]

    written = []
    for rel, text in files.items():
        path = folder / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        written.append(path)
    return written
