# Release policy

## Versioning

Each tool carries its own version in its `pyproject.toml`, following semantic
versioning:

- **patch** — a bug fix that does not change output or flags
- **minor** — a new flag, a new section, or a changed default
- **major** — a removed flag, or a changed output format a script may parse

The collection as a whole has no version. A tool's version appears in its
`CHANGELOG.md`, in `--version`, and in its release tag.

## Tags

`<tool>-v<version>`, for example `dirstat-v0.1.0`. A tag is created only after the
tool is published and `tools-ci.yml` is green on `main`.

## What publishing means here

Publishing a tool to `tools/` is not a release. It is the point at which the tool
becomes part of `main` and appears in the README table. A release tag is a
separate, deliberate step.

## What is not automated

There is no release workflow. Tagging is manual, and nothing is published to
PyPI. If that changes, this file changes first.
