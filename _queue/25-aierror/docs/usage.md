# aierror - usage

Explain a Python, JavaScript or Java stack trace in plain language, locally, with no model and no API key.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py crash.log`

explain a Python traceback in a file

### `python src/main.py web.log`

explain a Node or browser stack trace

### `tail -50 app.log | python src/main.py`

read from stdin; the last stack trace in the text is explained

### `python src/main.py crash.log --json`

JSON report for scripts: language, error kind, message, frames, location, chain

### `python src/main.py crash.log --all`

show every stack frame instead of the first five

## Exit codes

| code | meaning |
| --- | --- |
| 0 | success - a stack trace was found and explained |
| 1 | the tool ran but reported a problem - no stack trace was found |
| 2 | bad arguments, or the input could not be read |

## Notes

- Supported inputs: Python tracebacks (including chained exceptions and
  `SyntaxError`), Node/browser JavaScript stack traces, and Java stack traces
  with `Caused by:` blocks.
- The explanation comes from a built-in table of common errors. It is not a
  model and makes no network calls: no API key, no telemetry, nothing leaves
  the machine.
- "your code" means the frame is not in the standard library, `site-packages`,
  `node_modules` or `java.*`. If every frame is library code, the innermost
  frame is shown and labelled.
- The input is read through a 2 MiB cap and long fields are trimmed, so a huge
  log cannot exhaust memory.
- A trace that is cut off part-way is reported as "no stack trace found"
  (exit 1) rather than guessed at.
