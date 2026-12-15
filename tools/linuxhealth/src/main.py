"""Compatibility shim.

The real module is ``linuxhealth_main``, which is what gets installed and what gives
this tool a unique import name (DT-20261215-054). ``python src/main.py`` and
``python -m main`` keep working exactly as before.
"""
from __future__ import annotations

import sys

from linuxhealth_main import *  # noqa: F401,F403
from linuxhealth_main import main  # noqa: F401

__version__ = "0.1.0"


def human_bytes(num: float) -> str:
    """Format a byte count as GiB/MiB/KiB, one decimal place."""
    step = 1024.0
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if abs(num) < step or unit == "TiB":
            if unit == "B":
                return "{0:.0f} {1}".format(num, unit)
            return "{0:.1f} {1}".format(num, unit)
        num /= step
    return "{0:.1f} TiB".format(num)  # pragma: no cover - unreachable


def bar(pct: float, width: int = 20) -> str:
    """A text progress bar, e.g. ``[#####---------------]``."""
    pct = max(0.0, min(100.0, float(pct)))
    filled = int(round(width * pct / 100.0))
    return "[{0}{1}]".format("#" * filled, "-" * (width - filled))


def human_uptime(seconds: float) -> str:
    seconds = int(seconds)
    days, rest = divmod(seconds, 86400)
    hours, rest = divmod(rest, 3600)
    minutes = rest // 60
    parts = []
    if days:
        parts.append("{0}d".format(days))
    if hours or days:
        parts.append("{0}h".format(hours))
    parts.append("{0}m".format(minutes))
    return " ".join(parts)


def build_report(top: int = 5, disk_path: str = "/") -> dict:
    """Collect everything the report needs into one plain dictionary."""
    mem = collect.read_meminfo()
    load1, load5, load15 = collect.read_loadavg()
    disk = collect.disk_usage(disk_path)
    processes = collect.top_processes(top)
    failed = collect.failed_units()
    cpu_count = os.cpu_count() or 1

    return {
        "tool": "linuxhealth",
        "version": __version__,
        "host": platform.node(),
        "kernel": platform.release(),
        "cpus": cpu_count,
        "uptime_seconds": round(collect.read_uptime_seconds(), 1),
        "load": {"1m": load1, "5m": load5, "15m": load15, "per_cpu": round(load1 / cpu_count, 2)},
        "memory": {
            "total_kb": mem.total_kb,
            "used_kb": mem.used_kb,
            "available_kb": mem.available_kb,
            "used_percent": mem.used_percent,
            "swap_total_kb": mem.swap_total_kb,
            "swap_used_percent": mem.swap_used_percent,
        },
        "disk": {
            "mount": disk.mount,
            "total": disk.total,
            "used": disk.used,
            "free": disk.free,
            "used_percent": disk.percent,
        },
        "top_processes": [
            {"pid": p.pid, "name": p.name, "rss_kb": p.rss_kb} for p in processes
        ],
        "failed_units": failed,
    }


def render_text(report: dict) -> str:
    """A compact human-readable version of the report."""
    mem = report["memory"]
    disk = report["disk"]
    lines = [
        "linuxhealth {0}  |  {1}  |  kernel {2}  |  {3} cpu(s)".format(
            report["version"], report["host"], report["kernel"], report["cpus"]
        ),
        "uptime {0}    load {1} {2} {3}  ({4}/cpu)".format(
            human_uptime(report["uptime_seconds"]),
            report["load"]["1m"],
            report["load"]["5m"],
            report["load"]["15m"],
            report["load"]["per_cpu"],
        ),
        "",
        "MEMORY  {0}  {1:>5.1f}%  {2} / {3}".format(
            bar(mem["used_percent"]),
            mem["used_percent"],
            human_bytes(mem["used_kb"] * 1024),
            human_bytes(mem["total_kb"] * 1024),
        ),
    ]
    if mem["swap_total_kb"]:
        lines.append(
            "SWAP    {0}  {1:>5.1f}%".format(bar(mem["swap_used_percent"]), mem["swap_used_percent"])
        )
    lines.append(
        "DISK    {0}  {1:>5.1f}%  {2} / {3}  free {4}".format(
            bar(disk["used_percent"]),
            disk["used_percent"],
            human_bytes(disk["used"]),
            human_bytes(disk["total"]),
            human_bytes(disk["free"]),
        )
    )

    if report["top_processes"]:
        lines.append("")
        lines.append("TOP PROCESSES BY MEMORY")
        for proc in report["top_processes"]:
            lines.append(
                "  {0:>7}  {1:<24} {2:>10}".format(
                    proc["pid"], proc["name"][:24], human_bytes(proc["rss_kb"] * 1024)
                )
            )

    lines.append("")
    if report["failed_units"] is None:
        lines.append("FAILED SERVICES  unavailable (systemctl could not be run here)")
        return "\n".join(lines)
    if report["failed_units"]:
        lines.append("FAILED SERVICES ({0})".format(len(report["failed_units"])))
        for unit in report["failed_units"]:
            lines.append("  - {0}".format(unit))
    else:
        lines.append("FAILED SERVICES  none")
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="linuxhealth",
        description="One-screen health report for a Linux box: load, memory, disk, "
        "top processes and failed systemd units.",
    )
    parser.add_argument("--json", action="store_true", help="print machine-readable JSON")
    parser.add_argument(
        "--top", type=int, default=5, metavar="N", help="how many processes to list (default: 5)"
    )
    parser.add_argument(
        "--path", default="/", metavar="DIR", help="filesystem to report on (default: /)"
    )
    parser.add_argument("--version", action="version", version="%(prog)s " + __version__)
    args = parser.parse_args(argv)

    if args.top < 1:
        print("linuxhealth: --top must be at least 1", file=sys.stderr)
        return 2
    if not os.path.isdir(args.path):
        print("linuxhealth: {0} is not a folder".format(args.path), file=sys.stderr)
        return 2

    try:
        report = build_report(top=args.top, disk_path=args.path)
    except FileNotFoundError as exc:
        print(
            "linuxhealth: cannot read {0} - this tool needs Linux with /proc mounted".format(
                exc.filename
            ),
            file=sys.stderr,
        )
        return 1
    except OSError as exc:
        print("linuxhealth: {0}".format(exc), file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(render_text(report))
    # DT-20261215-005: a check that could not run is not a healthy result.
    return 1 if report["failed_units"] is None else 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
