# seoaudit - usage

Audit one page's on-page SEO basics: title, description, headings, alt text and size.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py page.html`

audit a local HTML file

### `python src/main.py https://example.com/`

fetch one page and audit it

### `cat page.html | python src/main.py`

audit a page from stdin

### `python src/main.py page.html --strict`

fail on warnings as well as errors

### `python src/main.py page.html --json`

machine-readable report


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- One page, one request: links are counted, never crawled. Use a crawler for a whole site.
- Title and description lengths are the usual 15-60 and 50-160 character guides, not a hard rule.
- An empty `alt=""` counts as alt text: it marks an image as decorative on purpose.
- The byte limit is enforced while reading, so a huge or endless response cannot exhaust memory.
- `--strict` turns warnings into a non-zero exit, for CI.

## What it checks

| Problem | Level | Why it matters |
| --- | --- | --- |
| no `<title>` | error | search results have no headline to show |
| `<title>` shorter than 15 or longer than 60 characters | warning | short titles waste the slot, long ones get cut off |
| no meta description | warning | search engines invent one from the page |
| meta description shorter than 50 or longer than 160 characters | warning | it gets cut off in results |
| no `<!DOCTYPE html>` | warning | browsers may render in quirks mode |
| `<html>` with no `lang` | warning | screen readers cannot pick a voice |
| no `<meta charset>` | warning | non-ASCII text can be mis-decoded |
| no viewport meta tag | warning | mobile browsers zoom out the page |
| no `<h1>`, more than one, or an empty one | warning | the main topic is unclear |
| a heading level that jumps (h1 to h3) | warning | the outline is broken |
| images with no `alt` attribute | warning | alt text is missing; `alt=""` is fine for decorative images |
| no `<link rel="canonical">` | info | duplicates may compete with this URL |
| meta robots `noindex` | info | search engines will not list the page |
| more than 500 KB of HTML | warning | large markup slows first paint |
| fewer than 50 words in over 20 KB of HTML | info | little content for the size |

Errors make the tool exit 1. Warnings exit 0 unless you pass `--strict`.

## Using it in CI

```bash
python src/main.py public/index.html --strict --json > seo-report.json
```

Exit 1 fails the step, and the JSON report says which check fired.
