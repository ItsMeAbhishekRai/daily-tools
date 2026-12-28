# Changelog

All notable changes to aitext are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## Unreleased

Nothing yet.

## [0.1.0] - 2026-12-15

### Added

- summarise, rewrite or explain, with a prompt written for each job
- local Ollama by default - no API key, no data leaving the machine
- works with any OpenAI-compatible endpoint via AI_BASE_URL and AI_API_KEY
- `--dry-run` shows the prompt and sends nothing
- long input is truncated at a documented limit instead of failing
- clear error telling you how to install a model when none is running
