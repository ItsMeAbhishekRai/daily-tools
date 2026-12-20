# Contributing to headers

Thanks for wanting to help. This tool is small on purpose: the whole thing is
`src/headers_main.py` (`src/main.py` is a one-line shim), so read it before you
change it.

## Setup

```bash
git clone https://github.com/ItsMeAbhishekRai/daily-tools.git
cd daily-tools/_queue/22-headers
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
- error messages start with `headers:` and go to stderr

## Reporting a bug

Open an issue with the command you ran, the output you got, and what you
expected. If the output contains anything private, cut it out first.

## Security issues

Do not open a public issue - see [SECURITY.md](SECURITY.md).
