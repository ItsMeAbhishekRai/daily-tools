# robots - usage

Read a robots.txt the way a crawler does: what it blocks, what it gets wrong, and why.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py robots.txt`

summarise the file: groups, rules, sitemaps, findings

### `python src/main.py robots.txt --test /admin/`

is /admin/ allowed for an unnamed crawler?

### `python src/main.py robots.txt -a Googlebot -t /private/`

test as a specific crawler

### `curl -s https://example.com/robots.txt | python src/main.py -`

read from stdin

### `python src/main.py robots.txt --json --fail-on medium`

machine-readable report, fail on medium findings


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- Matching follows RFC 9309: the most specific `User-agent` token wins, groups with the same token are merged, the longest matching pattern wins, and `Allow` wins a tie.
- `*` matches any run of characters; a trailing `$` anchors the pattern to the end of the path. A `$` anywhere else is literal, and the tool tells you so.
- An empty `Disallow:` means "allow everything" and is ignored, as crawlers do - it is not the same as `Disallow: /`.
- The file is capped at 2 MiB and 5,000 rules, a tested path at 4,096 characters, and a file larger than 500 KiB is flagged because most crawlers stop reading there.
- Exit code 1 means a finding at or above `--fail-on` (default `high`), or a tested path that is blocked. Use `--fail-on none` to report without failing.
