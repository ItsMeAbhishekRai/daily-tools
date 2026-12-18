# Contributing to qrgen

Thanks for wanting to help. This tool is one module, `src/qrgen_main.py`, plus a
shim at `src/main.py`, so read it before you change it.

## Setup

```bash
git clone https://github.com/ItsMeAbhishekRai/daily-tools.git
cd daily-tools/_queue/22-qrgen
pip install -e ".[dev]"
```

## Running the tests

```bash
pytest -q
```

The golden matrices in `tests/test_main.py` came from an independent
implementation. If you change the encoder and those tests fail, one of the two
is wrong - find out which before you touch the expected values.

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
- error messages start with `qrgen:` and go to stderr

## Reporting a bug

Open an issue with the command you ran, the output you got, and what you
expected. If the output contains anything private, cut it out first.

## Security issues

Do not open a public issue - see [SECURITY.md](SECURITY.md).
