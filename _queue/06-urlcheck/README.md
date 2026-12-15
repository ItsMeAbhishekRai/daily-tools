# urlcheck

![demo](docs/demo.gif)

[![tools CI](https://github.com/ItsMeAbhishekRai/daily-tools/actions/workflows/tools-ci.yml/badge.svg)](https://github.com/ItsMeAbhishekRai/daily-tools/actions/workflows/tools-ci.yml)

A `for` loop with `curl -s -o /dev/null -w "%{http_code}"` tells you the status
but not how long it took, and it never gives you a clean exit code. `urlcheck`
prints a table and exits non-zero when something is down, so it drops straight
into cron or CI.

```
$ urlcheck https://example.com https://httpbin.org/status/404
OK   200   0.184s  https://example.com
FAIL 404   0.093s  https://httpbin.org/status/404

2 checked, 1 failed
```

## Usage

```bash
urlcheck https://a.example https://b.example
urlcheck --file urls.txt                 # one URL per line, # for comments
urlcheck --file urls.txt --timeout 3
urlcheck --file urls.txt --json | jq '.[] | select(.ok == false)'
```

## Exit codes

| code | meaning |
| --- | --- |
| 0 | every URL answered with a 2xx or 3xx |
| 1 | at least one URL failed, or answered 4xx/5xx |
| 2 | no URLs given, or the file could not be read |

## In a cron

```bash
*/15 * * * * urlcheck --file ~/sites.txt --timeout 5 || echo "a site is down" | mail -s alert me@example.com
```

## License

MIT
