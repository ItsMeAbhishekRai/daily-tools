# Changelog

All notable changes to docask are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## Unreleased

Nothing yet.

## [0.1.0] - 2026-12-15

### Added

- searches .md, .txt, .rst, .py, .json and .yml files in a folder
- ranks paragraphs by rare-word overlap, so specific words win over common ones
- shows the score and the file for every passage, so you can check the answer
- `--model` writes a prose answer with a local Ollama model
- `--json` for scripting; exit code 1 when nothing matches
