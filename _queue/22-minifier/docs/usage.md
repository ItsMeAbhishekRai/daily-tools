# minifier - usage

Strip whitespace and comments from HTML and CSS, with a size report.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py index.html`

minify the page, print it to stdout and the size report to stderr

### `python src/main.py style.css -o style.min.css`

write the exact minified bytes to a file and print the report

### `python src/main.py index.html --aggressive`

also drop whitespace-only text between tags (HTML only)

### `python src/main.py index.html --check`

write nothing; exit 1 when the input is not already minified

### `cat page.html | python src/main.py --type html`

read from stdin; `--type auto` (the default) guesses from the extension, then the content

## Exit codes

| code | meaning |
| --- | --- |
| 0 | success (with `--check`: the input is already minified) |
| 1 | `--check` found the input is not minified |
| 2 | bad arguments, unreadable input, or output that would overwrite the input |

## Notes

- `<pre>`, `<textarea>`, `<script>` and `<style>` content is copied verbatim; CSS strings are never rewritten
- Whitespace between inline tags is kept as one space unless you pass `--aggressive`
- Conditional comments (`<!--[if ...]>`) are kept; every other HTML comment is removed
- Input is limited to 10 MB and must be UTF-8; a UTF-8 BOM is stripped
- `-o` writes exactly the minified bytes; stdout adds one trailing newline
- The tool never rewrites its input file, and never uses the network
