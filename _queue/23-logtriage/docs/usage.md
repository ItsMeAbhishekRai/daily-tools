# logtriage - usage

Cluster log lines into templates and point at the unusual ones.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py app.log`

triage one log file and print the report

### `python src/main.py app.log --top 5`

show only the five most common templates

### `python src/main.py app.log --rare-max 2`

treat a template seen twice as rare too

### `python src/main.py app.log --late-window 20`

look for new templates in the last 20% of the log

### `python src/main.py app.log --rare-max 0`

report only late templates, no rare ones

### `python src/main.py app.log --max-lines 50000`

stop after 50,000 lines of a huge file

### `python src/main.py app.log --json`

machine-readable output

### `journalctl -u nginx | python src/main.py`

read from stdin instead of a file


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- Exit 1 means the tool ran and found unusual templates; it is not an error. Use `--json` and check `unusual_count` if you want to decide for yourself.
- **rare**: a template seen at most `--rare-max` times (default 1).
- **late**: a template first seen in the last `--late-window` percent of the lines (default 10) that is still small - at most a fifth of the log. A template that arrives late and then takes over is the new normal, not an anomaly.
- The late rule needs a log with a start: it only runs on 20 lines or more (`LATE_MIN_LINES` in `src/logtriage_main.py`).
- Masked before clustering, in this order: ISO, access-log and syslog timestamps, a bare clock time, uuids, emails, IPv4 addresses, `0x` hex, long hex ids, numbers.
- Nothing is loaded whole: lines are streamed, and only the templates and up to two sample lines each are kept.
- A line longer than 4096 characters is cut before it is masked, and samples are cut to 400 characters.
- Blank lines are counted and skipped; they never become a template.
- IPv6 addresses and quoted strings are not masked - add a pattern to `MASKS` if your log needs it.
- The tool reports; it does not alert. Pipe `--json` into your own check if you want a threshold.
