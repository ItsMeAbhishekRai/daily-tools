# linuxhealth

![demo](docs/demo.gif)

[![CI](https://github.com/ItsMeAbhishekRai/daily-tools/actions/workflows/linuxhealth.yml/badge.svg)](https://github.com/ItsMeAbhishekRai/daily-tools/actions/workflows/linuxhealth.yml)
![python](https://img.shields.io/badge/python-3.10%2B-blue)
![dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)
![license](https://img.shields.io/badge/license-MIT-green)

One screen, one command: is this Linux box healthy or not?

`linuxhealth` reads `/proc` directly and prints load average, memory, swap,
disk usage, the hungriest processes and any failed systemd units. No
dependencies, no agent, no daemon, no root needed.

```
$ linuxhealth
linuxhealth 0.1.0  |  build-box  |  kernel 6.8.0-45-generic  |  8 cpu(s)
uptime 3d 4h 12m    load 0.52 0.41 0.30  (0.06/cpu)

MEMORY  [############--------]   62.5%  3.8 GiB / 7.6 GiB
SWAP    [#####---------------]   25.0%
DISK    [###############-----]   74.2%  41.1 GiB / 58.0 GiB  free 16.9 GiB

TOP PROCESSES BY MEMORY
       1234  firefox                  1.2 GiB
       5678  python3                640.1 MiB
       9012  postgres               312.4 MiB

FAILED SERVICES  none
```

## Why another monitor?

`top`, `free` and `df` each answer one question. When a box feels slow you
usually want all of them at once, plus the one thing nobody remembers to check:
failed services. `linuxhealth` is that single command, and it exits with
readable JSON when you need it in a script.

## Install

```bash
git clone https://github.com/ItsMeAbhishekRai/daily-tools.git
cd daily-tools/tools/linuxhealth
pip install -e .
```

Or run it without installing:

```bash
python -m linuxhealth.cli
```

## Usage

```bash
linuxhealth                      # the full report
linuxhealth --top 10             # ten processes instead of five
linuxhealth --path /var          # report on a different filesystem
linuxhealth --json | jq .memory  # machine-readable output
```

### JSON output

```json
{
  "tool": "linuxhealth",
  "host": "build-box",
  "load": { "1m": 0.52, "5m": 0.41, "15m": 0.3, "per_cpu": 0.06 },
  "memory": { "total_kb": 8000000, "used_percent": 62.5 },
  "disk": { "mount": "/", "used_percent": 74.2 },
  "top_processes": [{ "pid": 1234, "name": "firefox", "rss_kb": 1258291 }],
  "failed_units": []
}
```

`load.per_cpu` is the 1-minute load divided by the CPU count - above `1.0`
means work is queuing up.

## Use it in a cron or a check

```bash
# warn when memory is above 90%
linuxhealth --json | python3 -c "import json,sys; m=json.load(sys.stdin)['memory']; sys.exit(0 if m['used_percent'] < 90 else 1)"
```

Exit codes: `0` report printed, `1` a required `/proc` file could not be read
(so it is safe to use as a check).

## How it works

| Source | What it gives |
| --- | --- |
| `/proc/loadavg` | 1, 5 and 15 minute load averages |
| `/proc/meminfo` | total, available and used memory, swap |
| `/proc/uptime` | how long the box has been up |
| `shutil.disk_usage` | space on the chosen mount |
| `/proc/<pid>/statm` + `comm` | resident memory per process |
| `systemctl --failed` | failed units (skipped when systemd is absent) |

Every parser takes text or a path, which is why the whole thing is tested
without mocking a real machine.

## Development

```bash
pip install -e ".[dev]"
pytest -q
```

## Part of daily-tools

This tool lives in [`tools/linuxhealth`](https://github.com/ItsMeAbhishekRai/daily-tools/tree/main/tools/linuxhealth).

## License

MIT - see [LICENSE](LICENSE).
