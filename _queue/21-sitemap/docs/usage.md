# sitemap - usage

Validate a sitemap.xml: entry count, duplicates, bad URLs and broken dates.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py sitemap.xml`

check one sitemap and print a report

### `python src/main.py sitemap-index.xml`

check a sitemap index

### `python src/main.py sitemap.xml --strict`

fail on warnings as well as errors

### `python src/main.py sitemap.xml --json`

machine-readable output

### `cat sitemap.xml | python src/main.py`

read from stdin


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- Limits are the ones in the sitemaps.org protocol: 50,000 URLs and 50 MB uncompressed per file.
- A gzipped `.xml.gz` sitemap must be uncompressed first: `gunzip -c s.xml.gz | python src/main.py`.
- Duplicates are an error here because crawlers drop them and they still count against the 50,000-entry limit.
- `--strict` turns warnings into a non-zero exit, for CI.

## What it checks

| Problem | Level | Why it matters |
| --- | --- | --- |
| `<loc>` missing, empty, relative, or not http/https | error | the entry is dropped |
| `<loc>` listed twice | error | dropped, and it still counts against 50,000 |
| `<loc>` with whitespace, or over 2048 characters | error / warning | crawlers truncate or refuse it |
| `<lastmod>` not a W3C datetime, or an impossible date | warning | the date is ignored |
| `<changefreq>` not one of the seven values | warning | the hint is ignored |
| `<priority>` outside 0.0-1.0, or not a number | warning | the hint is ignored |
| an element that does not belong in a sitemap | warning | it is ignored |
| more than one host in one file | warning | only verified hosts may be listed |
| more than 50,000 entries, or a file over 50 MB | error | the protocol limit |

Errors make the tool exit 1. Warnings exit 0 unless you pass `--strict`.

## Reading a gzipped sitemap

```bash
gunzip -c sitemap.xml.gz | python src/main.py
```

## Using it in CI

```bash
python src/main.py public/sitemap.xml --strict --json > sitemap-report.json
```

Exit 1 fails the step, and the JSON file says exactly which entries were wrong.
