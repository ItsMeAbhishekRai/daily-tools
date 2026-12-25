# Changelog

All notable changes to minifier are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## Unreleased

Nothing yet.

## [0.1.0] - 2026-12-25

### Added

- Minifies HTML: removes comments, collapses whitespace in text and inside tags
- Minifies CSS: removes comments, collapses whitespace, drops the last `;` before `}`
- Leaves `<pre>`, `<textarea>`, `<script>`, `<style>` content and CSS strings verbatim
- Size report with original bytes, minified bytes and percent saved
- `-o FILE`, `--check`, `--json`, stdin and `--aggressive`
