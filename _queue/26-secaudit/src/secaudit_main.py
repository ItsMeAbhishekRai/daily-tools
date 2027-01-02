"""secaudit - a read-only server hardening checklist, in one command.

Three checks, all local and offline:

1. ``sshd_config`` - directives that weaken SSH (root login, empty passwords,
   X11 forwarding, too many auth tries, protocol 1, world-writable config).
2. Listening TCP sockets - read from ``/proc/net/tcp`` and ``/proc/net/tcp6``,
   or from a file in the same format, with well-known risky ports called out.
3. World-writable files and directories - a bounded walk of one directory you
   name.

Nothing is changed and nothing is sent anywhere: the tool opens files for
reading only, runs no command, and makes no network call. Every finding names
the file and line it came from, and every finding comes with the fix.
"""
from __future__ import annotations

import argparse
import glob
import ipaddress
import json
import os
import re
import stat
import struct
import sys

VERSION = "0.1.0"

SEVERITIES = ("critical", "high", "medium", "low")
RANK = {name: index for index, name in enumerate(SEVERITIES)}
PENALTY = {"critical": 25, "high": 15, "medium": 5, "low": 2}
DOWNGRADE = {"critical": "high", "high": "medium", "medium": "low", "low": "low"}

# Bounds. A hardening check must never be the reason a box runs out of memory.
MAX_CONFIG_BYTES = 256 * 1024
MAX_INCLUDE_FILES = 32
MAX_INCLUDE_DEPTH = 4
MAX_ENTRIES_LIMIT = 5_000_000
DEFAULT_MAX_ENTRIES = 20_000
DEFAULT_MAX_DEPTH = 6

PROC_TCP = "/proc/net/tcp"
PROC_TCP6 = "/proc/net/tcp6"
DEFAULT_SSHD_CONFIG = "/etc/ssh/sshd_config"

# Pseudo filesystems that are never worth walking.
SKIP_DIRS = {"proc", "sys", "dev", "run"}

# port -> (service, severity, only when reachable off-host, why it matters)
RISKY_PORTS = {
    21: ("ftp", "high", False, "FTP sends the password in clear text"),
    23: ("telnet", "high", False, "telnet sends the password in clear text"),
    111: ("rpcbind", "medium", True, "rpcbind exposes RPC services to the network"),
    512: ("rexec", "high", False, "rexec trusts the user name the client claims"),
    513: ("rlogin", "high", False, "rlogin trusts the client's address"),
    514: ("rsh", "high", False, "rsh sends everything in clear text"),
    2049: ("nfs", "medium", True, "NFS exports are reachable from the network"),
    2375: ("docker", "high", False, "the unencrypted Docker API is root on the host"),
    3306: ("mysql", "medium", True, "MySQL is reachable from the network"),
    3389: ("rdp", "medium", True, "RDP is reachable from the network"),
    5432: ("postgres", "medium", True, "PostgreSQL is reachable from the network"),
    5900: ("vnc", "medium", True, "VNC is reachable from the network"),
    6379: ("redis", "high", True, "Redis has no authentication by default"),
    9200: ("elasticsearch", "medium", True, "Elasticsearch has no authentication by default"),
    11211: ("memcached", "high", True, "memcached is unauthenticated and abused for amplification"),
    27017: ("mongodb", "medium", True, "MongoDB is reachable from the network"),
}

# A world-writable file with one of these names can hand over the whole box.
SENSITIVE_NAMES = {
    "passwd", "shadow", "group", "gshadow", "sudoers", "authorized_keys",
    "sshd_config", "known_hosts", "crontab", "ld.so.preload",
}
SENSITIVE_PARTS = {
    "sudoers.d", "cron.d", "cron.daily", "cron.hourly", "cron.weekly",
    "cron.monthly", "pam.d", ".ssh", "ssh", "systemd",
}

# sshd treats "Keyword value" and "Keyword=value" the same way.
SEPARATOR = re.compile(r"[\s=]+")


class AuditError(Exception):
    """A path the user named could not be read, or is not usable."""


def read_text(path: str, limit: int = MAX_CONFIG_BYTES):
    """Read a regular file as text, never more than ``limit`` bytes.

    Returns ``(text, truncated)``. The read itself is bounded, so pointing the
    tool at a device or a huge file cannot exhaust memory.
    """
    try:
        info = os.stat(path)
    except OSError as exc:
        raise AuditError("{0}: {1}".format(path, exc.strerror or exc))
    if not stat.S_ISREG(info.st_mode):
        raise AuditError("{0}: not a regular file".format(path))
    try:
        with open(path, "rb") as handle:
            data = handle.read(limit + 1)
    except OSError as exc:
        raise AuditError("{0}: {1}".format(path, exc.strerror or exc))
    truncated = len(data) > limit
    return data[:limit].decode("utf-8", "replace"), truncated


def make_finding(check, code, severity, title, location, detail, fix):
    """One finding. Every field is filled in - a finding without a fix is noise."""
    return {
        "check": check,
        "code": code,
        "severity": severity,
        "title": title,
        "location": location,
        "detail": detail,
        "fix": fix,
    }


# --------------------------------------------------------------------------- #
# 1. sshd_config
# --------------------------------------------------------------------------- #

def load_sshd(path: str):
    """Parse a sshd_config, following Include in the order sshd does.

    sshd keeps the first value it sees for a keyword, so a drop-in file that is
    Included before the directive it overrides wins. Returns ``(settings,
    sources)`` where each setting carries its value, file and line number.
    """
    settings = {}
    sources = []
    seen = set()

    def load(config_path: str, depth: int) -> None:
        if depth > MAX_INCLUDE_DEPTH or len(seen) >= MAX_INCLUDE_FILES:
            return
        real = os.path.realpath(config_path)
        if real in seen:
            return
        seen.add(real)
        text, truncated = read_text(config_path)
        sources.append({"path": config_path, "truncated": truncated})
        for lineno, raw in enumerate(text.splitlines(), 1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            parts = SEPARATOR.split(line, maxsplit=1)
            keyword = parts[0].lower()
            value = parts[1].strip() if len(parts) > 1 else ""
            if keyword == "include":
                base = os.path.dirname(os.path.abspath(config_path))
                for pattern in value.split():
                    if not os.path.isabs(pattern):
                        pattern = os.path.join(base, pattern)
                    for match in sorted(glob.glob(pattern))[:MAX_INCLUDE_FILES]:
                        if match.lower().endswith(".conf") and os.path.isfile(match):
                            load(match, depth + 1)
                continue
            if keyword not in settings:
                settings[keyword] = {"value": value, "file": config_path, "line": lineno}

    load(path, 0)
    return settings, sources


def check_sshd(config_path: str, settings: dict) -> list:
    """Turn the parsed sshd settings into findings."""
    findings = []

    def where(keyword):
        entry = settings.get(keyword)
        if entry is None:
            return None, None
        return entry["file"] + ":" + str(entry["line"]), entry["value"]

    def token(value):
        return value.split()[0].lower() if value else ""

    def add(code, severity, title, location, detail, fix):
        findings.append(make_finding("ssh", code, severity, title, location, detail, fix))

    location, value = where("permitrootlogin")
    if value is None:
        add("SSH-ROOT-LOGIN-DEFAULT", "low", "PermitRootLogin is not set", config_path,
            "OpenSSH then allows root to log in with a key (prohibit-password)",
            "set PermitRootLogin no")
    elif token(value) == "yes":
        add("SSH-ROOT-LOGIN", "high", "PermitRootLogin " + value, location,
            "root can log in over SSH with a password", "set PermitRootLogin no")
    elif token(value) in ("prohibit-password", "without-password"):
        add("SSH-ROOT-LOGIN-KEY", "low", "PermitRootLogin " + value, location,
            "root can still log in with a key, so a stolen key is the whole box",
            "set PermitRootLogin no and use a normal user with sudo")
    elif token(value) not in ("no", "forced-commands-only"):
        add("SSH-ROOT-LOGIN-UNKNOWN", "low", "PermitRootLogin " + value, location,
            "this value is not one OpenSSH documents", "set PermitRootLogin no")

    location, value = where("passwordauthentication")
    if value is None:
        add("SSH-PASSWORD-DEFAULT", "medium", "PasswordAuthentication is not set", config_path,
            "OpenSSH defaults it to yes, so passwords are accepted over SSH",
            "set PasswordAuthentication no and log in with keys")
    elif token(value) == "yes":
        add("SSH-PASSWORD-LOGIN", "medium", "PasswordAuthentication yes", location,
            "an SSH password can be guessed or reused from another leak",
            "set PasswordAuthentication no and log in with keys")

    location, value = where("permitemptypasswords")
    if value is not None and token(value) == "yes":
        add("SSH-EMPTY-PASSWORD", "critical", "PermitEmptyPasswords yes", location,
            "any account with an empty password can log in over SSH",
            "set PermitEmptyPasswords no")

    location, value = where("pubkeyauthentication")
    if value is not None and token(value) == "no":
        add("SSH-PUBKEY-OFF", "medium", "PubkeyAuthentication no", location,
            "key-based login is switched off, so a password is the only way in",
            "set PubkeyAuthentication yes")

    location, value = where("x11forwarding")
    if value is not None and token(value) == "yes":
        add("SSH-X11", "low", "X11Forwarding yes", location,
            "X11 forwarding widens what a compromised session can reach",
            "set X11Forwarding no")

    location, value = where("maxauthtries")
    if value is not None:
        try:
            tries = int(token(value))
        except ValueError:
            add("SSH-MAXAUTH-NAN", "low", "MaxAuthTries " + value, location,
                "this is not a number, so sshd falls back to its default of 6",
                "set MaxAuthTries 4")
        else:
            if tries > 4:
                add("SSH-MAXAUTH", "low", "MaxAuthTries " + str(tries), location,
                    "sshd allows {0} guesses per connection".format(tries),
                    "set MaxAuthTries 4")

    location, value = where("protocol")
    if value is not None and "1" in token(value).split(","):
        add("SSH-PROTOCOL1", "high", "Protocol 1", location,
            "SSH protocol 1 is broken and long deprecated",
            "remove the Protocol line, or set Protocol 2")

    # The main file's own permissions matter: a world-writable sshd_config lets
    # any local user turn these settings back on.
    try:
        mode = os.stat(config_path).st_mode
    except OSError:
        mode = 0
    if mode & 0o002:
        add("SSH-CONFIG-WORLD-WRITABLE", "high", "sshd_config is world-writable", config_path,
            "any local user can change the SSH configuration",
            "chmod 600 {0}".format(config_path))
    elif mode & 0o020:
        add("SSH-CONFIG-GROUP-WRITABLE", "medium", "sshd_config is group-writable", config_path,
            "anyone in the file's group can change the SSH configuration",
            "chmod 600 {0}".format(config_path))

    findings.sort(key=lambda f: (RANK[f["severity"]], f["code"]))
    return findings


# --------------------------------------------------------------------------- #
# 2. listening sockets
# --------------------------------------------------------------------------- #

def decode_address(text: str):
    """Decode the little-endian hex address that /proc/net/tcp prints."""
    try:
        if len(text) == 8:
            return ipaddress.IPv4Address(struct.pack("<I", int(text, 16)))
        if len(text) == 32:
            words = [int(text[i:i + 8], 16) for i in range(0, 32, 8)]
            return ipaddress.IPv6Address(b"".join(struct.pack("<I", word) for word in words))
    except (ValueError, struct.error):
        return None
    return None


def parse_sockets(text: str) -> list:
    """Every listening TCP socket in /proc/net/tcp format, as (address, port)."""
    sockets = []
    for raw in text.splitlines():
        fields = raw.split()
        if len(fields) < 4 or not fields[0].endswith(":"):
            continue
        local, state = fields[1], fields[3]
        if state.upper() != "0A":  # 0A is TCP_LISTEN
            continue
        if ":" not in local:
            continue
        address_hex, port_hex = local.rsplit(":", 1)
        try:
            port = int(port_hex, 16)
        except ValueError:
            continue
        address = decode_address(address_hex)
        if address is None or not 0 < port < 65536:
            continue
        sockets.append((str(address), port))
    seen = set()
    unique = []
    for item in sockets:
        if item not in seen:
            seen.add(item)
            unique.append(item)
    return unique


def is_loopback(address: str) -> bool:
    """True when the socket only accepts connections from this machine."""
    try:
        parsed = ipaddress.ip_address(address)
    except ValueError:
        return False
    mapped = getattr(parsed, "ipv4_mapped", None)
    return bool(mapped.is_loopback) if mapped is not None else parsed.is_loopback


def classify_socket(address: str, port: int):
    """A finding for a risky listening socket, or None when it is unremarkable."""
    entry = RISKY_PORTS.get(port)
    if entry is None:
        return None
    service, severity, exposed_only, why = entry
    loopback = is_loopback(address)
    if exposed_only and loopback:
        return None
    if loopback:
        severity = DOWNGRADE[severity]
        why += " - reachable from this machine only"
    return make_finding(
        "ports", "PORT-" + service.upper(), severity,
        "{0} listening".format(service),
        "{0}:{1} (tcp)".format(address, port), why,
        "bind {0} to 127.0.0.1, or firewall port {1}".format(service, port),
    )


def check_ports(sockets: list) -> list:
    findings = []
    for address, port in sockets:
        finding = classify_socket(address, port)
        if finding is not None:
            findings.append(finding)
    findings.sort(key=lambda f: (RANK[f["severity"]], f["title"]))
    return findings


# --------------------------------------------------------------------------- #
# 3. world-writable files and directories
# --------------------------------------------------------------------------- #

def is_sensitive(path: str) -> bool:
    """True when a world-writable file here is a straight path to root."""
    parts = [part for part in path.replace("\\", "/").split("/") if part]
    if not parts:
        return False
    if parts[-1] in SENSITIVE_NAMES:
        return True
    return any(part in SENSITIVE_PARTS for part in parts[:-1])


def scan_world_writable(root: str, max_entries: int = DEFAULT_MAX_ENTRIES,
                        max_depth: int = DEFAULT_MAX_DEPTH):
    """Walk one directory, bounded in entries and depth, and report what is 0666.

    Symlinks are never followed, so a link planted in a scanned directory cannot
    pull the walk outside it. Returns ``(findings, stats)``.
    """
    findings = []
    stats = {"scanned": 0, "flagged": 0, "errors": 0, "truncated": False, "depth_limited": 0}
    top = os.path.abspath(root)
    stack = [(top, 0)]
    while stack:
        current, depth = stack.pop()
        try:
            iterator = os.scandir(current)
        except OSError:
            stats["errors"] += 1
            continue
        with iterator:
            for entry in iterator:
                if stats["scanned"] >= max_entries:
                    stats["truncated"] = True
                    break
                stats["scanned"] += 1
                try:
                    info = entry.stat(follow_symlinks=False)
                except OSError:
                    stats["errors"] += 1
                    continue
                mode = info.st_mode
                if stat.S_ISLNK(mode):
                    continue
                path = entry.path
                if current == os.sep and entry.name in SKIP_DIRS:
                    continue
                if mode & 0o002:
                    # Report the path relative to the directory that was scanned,
                    # so a finding reads the same wherever the tree is mounted.
                    shown = os.path.relpath(path, top)
                    if stat.S_ISDIR(mode):
                        if mode & 0o1000:
                            continue  # a sticky directory such as /tmp is normal
                        findings.append(make_finding(
                            "files", "FILE-WORLD-WRITABLE-DIR", "medium",
                            "world-writable directory", shown,
                            "any user can create, replace or delete files in this directory",
                            "chmod o-w {0}".format(shown)))
                    elif stat.S_ISREG(mode):
                        severity = "high" if is_sensitive(path) else "medium"
                        findings.append(make_finding(
                            "files", "FILE-WORLD-WRITABLE", severity,
                            "world-writable file", shown,
                            "any user can rewrite this file"
                            + (" - it is a sensitive configuration or key file"
                               if severity == "high" else ""),
                            "chmod o-w {0}".format(shown)))
                if stat.S_ISDIR(mode):
                    if depth + 1 <= max_depth:
                        stack.append((path, depth + 1))
                    else:
                        stats["depth_limited"] += 1
    findings.sort(key=lambda f: (RANK[f["severity"]], f["location"]))
    stats["flagged"] = len(findings)
    return findings, stats


# --------------------------------------------------------------------------- #
# report
# --------------------------------------------------------------------------- #

def summarise(findings: list) -> dict:
    """Counts by severity, the highest one present, and a 0-100 score."""
    counts = {name: 0 for name in SEVERITIES}
    for finding in findings:
        counts[finding["severity"]] += 1
    total = sum(counts.values())
    score = max(0, 100 - sum(PENALTY[name] * counts[name] for name in SEVERITIES))
    worst = next((name for name in SEVERITIES if counts[name]), None)
    return {"counts": counts, "total": total, "score": score, "worst": worst}


def build_report(settings_ok, sources, ssh_findings, socket_source, sockets,
                 port_findings, scan_root, file_findings, file_stats, notes) -> dict:
    findings = list(ssh_findings) + list(port_findings) + list(file_findings)
    findings.sort(key=lambda f: (RANK[f["severity"]], f["check"], f["title"]))
    summary = summarise(findings)
    return {
        "version": VERSION,
        "findings": findings,
        "summary": summary,
        "checks": {
            "ssh": {"read": bool(settings_ok), "sources": sources,
                    "findings": len(ssh_findings)},
            "ports": {"source": socket_source, "listening": len(sockets),
                      "findings": len(port_findings)},
            "files": {"root": scan_root, "stats": file_stats,
                      "findings": len(file_findings)},
        },
        "notes": notes,
    }


def render(report: dict, max_findings: int = 50) -> str:
    """The plain-text checklist a person reads on the terminal."""
    checks = report["checks"]
    findings = report["findings"]
    lines = ["secaudit {0} - server hardening checklist (read-only)".format(report["version"]), ""]

    for check, heading in (("ssh", "SSH configuration"), ("ports", "Listening sockets"),
                           ("files", "World-writable paths")):
        detail = checks[check]
        shown = [f for f in findings if f["check"] == check]
        if check == "ssh":
            if not detail["read"]:
                lines.append("{0}: skipped".format(heading))
                continue
            where = ", ".join(source["path"] for source in detail["sources"])
            lines.append("{0}: {1}  ({2} flagged)".format(heading, where, detail["findings"]))
        elif check == "ports":
            if detail["source"] is None:
                lines.append("{0}: skipped".format(heading))
                continue
            lines.append("{0}: {1}  ({2} listening, {3} flagged)".format(
                heading, detail["source"], detail["listening"], detail["findings"]))
        else:
            if detail["root"] is None:
                lines.append("{0}: skipped (pass --scan-dir DIR to enable)".format(heading))
                continue
            stats = detail["stats"]
            lines.append("{0}: {1}  ({2} entries scanned, {3} flagged)".format(
                heading, detail["root"], stats["scanned"], detail["findings"]))
        for finding in shown[:max_findings]:
            lines.append("  [{0}] {1}".format(finding["severity"].upper(), finding["title"]))
            lines.append("        at {0}".format(finding["location"]))
            lines.append("        {0}".format(finding["detail"]))
            lines.append("        fix: {0}".format(finding["fix"]))
        if len(shown) > max_findings:
            lines.append("  ... and {0} more (raise --max-findings)".format(
                len(shown) - max_findings))
        if not shown:
            lines.append("  nothing to report")
        lines.append("")

    for note in report["notes"]:
        lines.append("note: {0}".format(note))

    summary = report["summary"]
    if summary["total"] == 0:
        lines.append("no findings - hardening score {0}/100".format(summary["score"]))
    else:
        lines.append("{0}  hardening score {1}/100".format(
            ", ".join("{0} {1}".format(summary["counts"][name], name) for name in SEVERITIES),
            summary["score"]))
    return "\n".join(lines)


def as_json(report: dict, failed: bool) -> str:
    payload = {
        "version": report["version"],
        "score": report["summary"]["score"],
        "counts": report["summary"]["counts"],
        "total": report["summary"]["total"],
        "worst": report["summary"]["worst"],
        "findings": report["findings"],
        "checks": report["checks"],
        "notes": report["notes"],
        "failed": failed,
    }
    return json.dumps(payload, indent=2, sort_keys=True)


# --------------------------------------------------------------------------- #
# command line
# --------------------------------------------------------------------------- #

def read_sockets(ports_file, notes: list):
    """Listening sockets from a named file, or from /proc/net/tcp and tcp6."""
    if ports_file is not None:
        text, truncated = read_text(ports_file)
        if truncated:
            notes.append("{0} was truncated at {1} bytes".format(ports_file, MAX_CONFIG_BYTES))
        return ports_file, parse_sockets(text)
    sockets = []
    found = []
    for path in (PROC_TCP, PROC_TCP6):
        try:
            text, _ = read_text(path)
        except AuditError:
            continue
        found.append(path)
        sockets.extend(parse_sockets(text))
    if not found:
        notes.append("no {0} or {1} on this system - pass --ports-file".format(
            PROC_TCP, PROC_TCP6))
        return None, []
    seen = set()
    unique = []
    for item in sockets:
        if item not in seen:
            seen.add(item)
            unique.append(item)
    return " + ".join(found), unique


def bounded_int(low: int, high: int):
    """An argparse type that refuses values outside the range it accepts."""
    def parse(text: str) -> int:
        try:
            value = int(text)
        except ValueError:
            raise argparse.ArgumentTypeError("not a whole number: {0!r}".format(text))
        if not low <= value <= high:
            raise argparse.ArgumentTypeError(
                "must be between {0} and {1}, got {2}".format(low, high, value))
        return value
    return parse


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="secaudit",
        description="Read-only server hardening checklist: sshd_config, listening "
                    "sockets and world-writable files.",
    )
    parser.add_argument("--sshd-config", default=DEFAULT_SSHD_CONFIG, metavar="PATH",
                        help="sshd_config to read (default: {0})".format(DEFAULT_SSHD_CONFIG))
    parser.add_argument("--no-sshd", action="store_true", help="skip the SSH check")
    parser.add_argument("--ports-file", metavar="PATH",
                        help="read listening sockets from this file in /proc/net/tcp "
                             "format (default: {0} and {1})".format(PROC_TCP, PROC_TCP6))
    parser.add_argument("--no-ports", action="store_true", help="skip the socket check")
    parser.add_argument("--scan-dir", metavar="DIR",
                        help="also look for world-writable files under DIR")
    parser.add_argument("--max-entries", type=bounded_int(1, MAX_ENTRIES_LIMIT),
                        default=DEFAULT_MAX_ENTRIES,
                        help="stop the directory walk after this many entries "
                             "(default: {0})".format(DEFAULT_MAX_ENTRIES))
    parser.add_argument("--max-depth", type=bounded_int(0, 64), default=DEFAULT_MAX_DEPTH,
                        help="how deep the directory walk goes (default: {0})".format(
                            DEFAULT_MAX_DEPTH))
    parser.add_argument("--max-findings", type=bounded_int(1, 1000), default=50,
                        help="how many findings to print per check (default: 50)")
    parser.add_argument("--fail-on", choices=["none"] + list(SEVERITIES), default="high",
                        help="exit 1 when a finding at or above this severity exists "
                             "(default: high)")
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    parser.add_argument("--version", action="version", version="secaudit " + VERSION)
    args = parser.parse_args(argv)

    notes = []
    try:
        settings, sources, ssh_findings = {}, [], []
        if not args.no_sshd:
            if os.path.exists(args.sshd_config):
                settings, sources = load_sshd(args.sshd_config)
                ssh_findings = check_sshd(args.sshd_config, settings)
                for source in sources:
                    if source["truncated"]:
                        notes.append("{0} was truncated at {1} bytes".format(
                            source["path"], MAX_CONFIG_BYTES))
            elif args.sshd_config != DEFAULT_SSHD_CONFIG:
                raise AuditError("{0}: no such file".format(args.sshd_config))
            else:
                notes.append("{0} not found - SSH check skipped".format(args.sshd_config))

        socket_source, sockets = (None, [])
        if not args.no_ports:
            socket_source, sockets = read_sockets(args.ports_file, notes)
        port_findings = check_ports(sockets)

        file_findings, file_stats = [], {"scanned": 0, "flagged": 0, "errors": 0,
                                         "truncated": False, "depth_limited": 0}
        scan_root = None
        if args.scan_dir is not None:
            if not os.path.isdir(args.scan_dir):
                raise AuditError("{0}: not a directory".format(args.scan_dir))
            scan_root = os.path.abspath(args.scan_dir)
            file_findings, file_stats = scan_world_writable(
                scan_root, args.max_entries, args.max_depth)
            if file_stats["truncated"]:
                notes.append("directory walk stopped after {0} entries - raise "
                             "--max-entries to see the rest".format(args.max_entries))
            if file_stats["errors"]:
                notes.append("{0} paths could not be read (permission denied)".format(
                    file_stats["errors"]))
    except AuditError as exc:
        print("secaudit: {0}".format(exc), file=sys.stderr)
        return 2

    report = build_report(bool(settings), sources, ssh_findings, socket_source, sockets,
                          port_findings, scan_root, file_findings, file_stats, notes)

    worst = report["summary"]["worst"]
    failed = args.fail_on != "none" and worst is not None and \
        RANK[worst] <= RANK[args.fail_on]

    print(as_json(report, failed) if args.json else render(report, args.max_findings))
    return 1 if failed else 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
