# logscan

![demo](docs/demo.gif)

[![tools CI](https://github.com/ItsMeAbhishekRai/daily-tools/actions/workflows/tools-ci.yml/badge.svg)](https://github.com/ItsMeAbhishekRai/daily-tools/actions/workflows/tools-ci.yml)

`awk` one-liners for access logs are everywhere and nobody remembers them.
`logscan` gives you the four things you actually check after a traffic spike:
who is hitting you, what they asked for, what broke, and how much you served.

```
$ logscan /var/log/nginx/access.log --top 3
4 lines, 4 parsed, 0 unparsed
errors (4xx/5xx): 2 (50.0%)
bytes sent: 736

methods  GET=3  POST=1
statuses 200=2  403=1  500=1

TOP IPS
        2  1.1.1.1
        2  2.2.2.2

TOP PATHS
        1  /index.html
        1  /style.css
        1  /admin
```

## Usage

```bash
logscan /var/log/nginx/access.log
logscan access.log --top 20
logscan access.log --json | jq '.top_ips'
tail -1000 access.log | logscan
```

## What it understands

The common and combined log formats — what nginx and Apache write by default.
Lines it cannot parse are counted in `unparsed` instead of breaking the run.

## License

MIT
