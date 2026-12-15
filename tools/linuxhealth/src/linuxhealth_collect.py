"""Collectors for Linux system health data.

Anything that reads from ``/proc`` takes an explicit path (or raw text) so the
parsers can be unit-tested without a real machine. Nothing here needs root and
nothing writes to the filesystem.
"""
from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from typing import List


@dataclass
class MemoryInfo:
    """Memory figures in kibibytes, straight from /proc/meminfo."""

    total_kb: int
    available_kb: int
    used_kb: int
    swap_total_kb: int
    swap_free_kb: int

    @property
    def used_percent(self) -> float:
        return percent(self.used_kb, self.total_kb)

    @property
    def swap_used_percent(self) -> float:
        return percent(self.swap_total_kb - self.swap_free_kb, self.swap_total_kb)


@dataclass
class DiskInfo:
    """Usage for one mount point, in bytes."""

    mount: str
    total: int
    used: int
    free: int
    percent: float


@dataclass
class ProcInfo:
    """A process and its resident memory, in kibibytes."""

    pid: int
    name: str
    rss_kb: int


def percent(part: int, whole: int) -> float:
    """Percentage of ``whole`` taken by ``part``, rounded to one decimal."""
    if not whole:
        return 0.0
    return round(100.0 * part / whole, 1)


def parse_meminfo(text: str) -> MemoryInfo:
    """Parse the contents of /proc/meminfo.

    Values without a number (HugePages_Total is fine, but odd vendor keys are
    not guaranteed) are skipped instead of raising.
    """
    values = {}
    for line in text.splitlines():
        key, sep, rest = line.partition(":")
        if not sep:
            continue
        rest = rest.strip()
        if not rest:
            continue
        try:
            values[key.strip()] = int(rest.split()[0])
        except ValueError:
            continue

    total = values.get("MemTotal", 0)
    available = values.get("MemAvailable", values.get("MemFree", 0))
    return MemoryInfo(
        total_kb=total,
        available_kb=available,
        used_kb=max(total - available, 0),
        swap_total_kb=values.get("SwapTotal", 0),
        swap_free_kb=values.get("SwapFree", 0),
    )


def read_meminfo(path: str = "/proc/meminfo") -> MemoryInfo:
    with open(path, "r", encoding="utf-8") as handle:
        return parse_meminfo(handle.read())


def parse_loadavg(text: str):
    """Return the 1, 5 and 15 minute load averages as floats."""
    fields = text.split()
    if len(fields) < 3:
        raise ValueError("loadavg needs at least three numbers")
    return tuple(float(value) for value in fields[:3])


def read_loadavg(path: str = "/proc/loadavg"):
    with open(path, "r", encoding="utf-8") as handle:
        return parse_loadavg(handle.read())


def parse_uptime(text: str) -> float:
    """Uptime in seconds from the first field of /proc/uptime."""
    return float(text.split()[0])


def read_uptime_seconds(path: str = "/proc/uptime") -> float:
    with open(path, "r", encoding="utf-8") as handle:
        return parse_uptime(handle.read())


def disk_usage(path: str = "/") -> DiskInfo:
    usage = shutil.disk_usage(path)
    return DiskInfo(
        mount=path,
        total=usage.total,
        used=usage.used,
        free=usage.free,
        percent=percent(usage.used, usage.total),
    )


def _page_size_kb() -> int:
    try:
        return os.sysconf("SC_PAGE_SIZE") // 1024
    except (ValueError, OSError, AttributeError):  # pragma: no cover - non-Linux
        return 4


def top_processes(limit: int = 5, proc_root: str = "/proc") -> List[ProcInfo]:
    """The ``limit`` processes using the most resident memory.

    Reads /proc/<pid>/statm and /proc/<pid>/comm, skipping any process that
    exits or is unreadable while we are looking at it.
    """
    if limit <= 0:
        return []
    try:
        entries = os.listdir(proc_root)
    except OSError:
        return []

    page_kb = _page_size_kb()
    found = []
    for entry in entries:
        if not entry.isdigit():
            continue
        base = os.path.join(proc_root, entry)
        try:
            with open(os.path.join(base, "statm"), "r", encoding="utf-8") as handle:
                rss_pages = int(handle.read().split()[1])
            with open(os.path.join(base, "comm"), "r", encoding="utf-8") as handle:
                name = handle.read().strip() or "?"
        except (OSError, IndexError, ValueError):
            continue
        found.append(ProcInfo(pid=int(entry), name=name, rss_kb=rss_pages * page_kb))

    found.sort(key=lambda proc: proc.rss_kb, reverse=True)
    return found[:limit]


def failed_units():
    """Names of failed systemd units, or None when the check could not run.

    DT-20261215-005: an empty list means "no failed units" and must never be
    returned for "systemctl is missing or refused to answer".
    """
    try:
        result = subprocess.run(
            ["systemctl", "--failed", "--no-legend", "--plain"],
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None

    units = []
    for line in result.stdout.splitlines():
        fields = line.split()
        if fields:
            units.append(fields[0].lstrip("*\u25cf").strip())
    return units
