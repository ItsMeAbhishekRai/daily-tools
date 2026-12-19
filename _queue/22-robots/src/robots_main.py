"""robots - read a robots.txt the way a crawler does, and see what it blocks.

You give it the file (or pipe it in on stdin). It parses the rules per RFC 9309,
reports what looks wrong, and answers one question per path: may this crawler
fetch it, and which rule decided that.

No network calls, no dependencies, nothing written to disk.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass, field
from urllib.parse import urlsplit

MAX_BYTES = 2 * 1024 * 1024
CRAWLER_READ_LIMIT = 500 * 1024
MAX_RULES = 5000
MAX_PATTERN = 1024
MAX_PATH = 4096

SEVERITY_RANK = {"high": 3, "medium": 2, "low": 1}
FAIL_THRESHOLD = {"none": 99, "low": 1, "medium": 2, "high": 3}

KNOWN_NONSTANDARD = ("host", "noindex", "request-rate")


class InputError(Exception):
    """The input could not be read or was too large."""


@dataclass
class Rule:
    allow: bool
    pattern: str
    line: int

    def label(self):
        return "{0}: {1}".format("Allow" if self.allow else "Disallow", self.pattern)

    def as_dict(self):
        return {"allow": self.allow, "pattern": self.pattern, "line": self.line}


@dataclass
class Group:
    agents: list
    rules: list = field(default_factory=list)
    line: int = 0
    crawl_delay: float = None

    def as_dict(self):
        return {
            "agents": list(self.agents),
            "line": self.line,
            "crawl_delay": self.crawl_delay,
            "rules": [rule.as_dict() for rule in self.rules],
        }


@dataclass
class Issue:
    severity: str
    code: str
    message: str
    line: int

    def as_dict(self):
        return {
            "severity": self.severity,
            "code": self.code,
            "message": self.message,
            "line": self.line,
        }


@dataclass
class Robots:
    source: str
    size: int
    groups: list
    sitemaps: list
    issues: list
    truncated: bool = False

    @property
    def rule_count(self):
        return sum(len(group.rules) for group in self.groups)

    def as_dict(self, agent=None, tests=None):
        return {
            "source": self.source,
            "bytes": self.size,
            "truncated": self.truncated,
            "agent": agent,
            "groups": [group.as_dict() for group in self.groups],
            "sitemaps": list(self.sitemaps),
            "findings": [issue.as_dict() for issue in self.issues],
            "tests": list(tests or []),
        }


def read_source(source):
    """Read robots.txt from a file or stdin, with a hard size cap."""
    if source == "-":
        data = sys.stdin.buffer.read(MAX_BYTES + 1)
        label = "<stdin>"
    else:
        if os.path.isdir(source):
            raise InputError("{0} is a directory - give it the robots.txt file".format(source))
        try:
            with open(source, "rb") as handle:
                data = handle.read(MAX_BYTES + 1)
        except OSError as exc:
            raise InputError("cannot read {0}: {1}".format(source, exc.strerror or exc))
        label = source
    if len(data) > MAX_BYTES:
        raise InputError(
            "{0} is larger than {1} bytes - refusing to parse it".format(label, MAX_BYTES)
        )
    text = data.decode("utf-8", "replace")
    if text.startswith("\ufeff"):
        text = text[1:]
    return text, label, len(data)


def parse(text, source="<memory>", size=None):
    """Parse robots.txt into groups, sitemaps and findings."""
    if size is None:
        size = len(text.encode("utf-8", "replace"))
    if text.startswith("\ufeff"):
        text = text[1:]
    groups = []
    sitemaps = []
    issues = []
    current = None
    rule_count = 0
    truncated = False
    seen = {}

    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "#" in line:
            line = line.split("#", 1)[0].strip()
            if not line:
                continue
        if ":" not in line:
            issues.append(Issue("low", "bad-line", "not a 'field: value' line - ignored", lineno))
            continue
        key, value = line.split(":", 1)
        key = key.strip().lower()
        value = value.strip()

        if key == "user-agent":
            if not value:
                issues.append(Issue("medium", "empty-agent", "User-agent with no value", lineno))
                continue
            if current is None or current.rules:
                current = Group([], [], lineno)
                groups.append(current)
            current.agents.append(value)
            continue

        if key in ("allow", "disallow"):
            if current is None or not current.agents:
                issues.append(
                    Issue(
                        "medium",
                        "rule-without-agent",
                        "'{0}' before any User-agent line - ignored".format(key),
                        lineno,
                    )
                )
                continue
            if value == "":
                if key == "allow":
                    note = "an empty Allow means nothing - ignored"
                    code = "empty-allow"
                else:
                    note = "an empty Disallow means 'allow everything' - ignored"
                    code = "empty-disallow"
                issues.append(Issue("low", code, note, lineno))
                continue
            if rule_count >= MAX_RULES:
                truncated = True
                break
            pattern = value
            if len(pattern) > MAX_PATTERN:
                pattern = pattern[:MAX_PATTERN]
                issues.append(
                    Issue(
                        "medium",
                        "long-pattern",
                        "pattern longer than {0} characters - truncated".format(MAX_PATTERN),
                        lineno,
                    )
                )
            rule_count += 1
            current.rules.append(Rule(key == "allow", pattern, lineno))
            if not pattern.startswith("/"):
                issues.append(
                    Issue(
                        "low",
                        "pattern-not-absolute",
                        "pattern '{0}' does not start with '/' - it may never match".format(pattern),
                        lineno,
                    )
                )
            if "$" in pattern[:-1]:
                issues.append(
                    Issue(
                        "low",
                        "dollar-in-middle",
                        "'$' only means end-of-path at the end of a pattern",
                        lineno,
                    )
                )
            pair = (key, pattern)
            group_seen = seen.setdefault(current.line, set())
            if pair in group_seen:
                issues.append(
                    Issue(
                        "low",
                        "duplicate-rule",
                        "duplicate rule '{0}: {1}'".format(key, pattern),
                        lineno,
                    )
                )
            else:
                group_seen.add(pair)
            continue

        if key == "sitemap":
            if not value:
                issues.append(Issue("low", "empty-sitemap", "Sitemap with no URL", lineno))
                continue
            if not value.lower().startswith(("http://", "https://")):
                issues.append(
                    Issue(
                        "medium",
                        "bad-sitemap",
                        "sitemap '{0}' is not an http(s) URL".format(value),
                        lineno,
                    )
                )
            sitemaps.append({"url": value, "line": lineno})
            continue

        if key == "crawl-delay":
            if current is None or not current.agents:
                issues.append(
                    Issue(
                        "medium",
                        "crawl-delay-without-agent",
                        "'crawl-delay' before any User-agent line - ignored",
                        lineno,
                    )
                )
                continue
            try:
                delay = float(value)
            except ValueError:
                issues.append(
                    Issue(
                        "medium",
                        "bad-crawl-delay",
                        "crawl-delay '{0}' is not a number - ignored".format(value),
                        lineno,
                    )
                )
                continue
            if delay < 0:
                issues.append(
                    Issue(
                        "medium",
                        "bad-crawl-delay",
                        "crawl-delay {0} is negative - ignored".format(value),
                        lineno,
                    )
                )
                continue
            current.crawl_delay = delay
            if delay > 60:
                issues.append(
                    Issue(
                        "low",
                        "slow-crawl-delay",
                        "crawl-delay {0:g}s is slower than 60s".format(delay),
                        lineno,
                    )
                )
            continue

        if key in KNOWN_NONSTANDARD:
            issues.append(
                Issue(
                    "low",
                    "nonstandard-directive",
                    "'{0}' is not in RFC 9309 - crawlers may ignore it".format(key),
                    lineno,
                )
            )
            continue

        issues.append(
            Issue("low", "unknown-directive", "'{0}' is not a robots.txt field - ignored".format(key), lineno)
        )

    if truncated:
        issues.append(
            Issue(
                "medium",
                "truncated",
                "stopped after {0} rules - the rest of the file was not read".format(MAX_RULES),
                0,
            )
        )
    if not groups:
        issues.append(
            Issue(
                "medium",
                "no-groups",
                "no User-agent groups - every crawler may fetch everything",
                0,
            )
        )
    if not sitemaps:
        issues.append(
            Issue(
                "medium",
                "no-sitemap",
                "no Sitemap: line - crawlers will not discover your sitemap from here",
                0,
            )
        )
    if groups and not any("*" in group.agents for group in groups):
        issues.append(
            Issue(
                "medium",
                "no-wildcard-group",
                "no 'User-agent: *' group - unnamed crawlers get full access",
                0,
            )
        )
    if size > CRAWLER_READ_LIMIT:
        issues.append(
            Issue(
                "medium",
                "large-file",
                "file is larger than {0} bytes - most crawlers stop reading there".format(
                    CRAWLER_READ_LIMIT
                ),
                0,
            )
        )

    for group in groups:
        if not group.rules:
            issues.append(
                Issue(
                    "low",
                    "group-without-rules",
                    "User-agent {0} has no rules - everything is allowed".format(
                        ", ".join(group.agents)
                    ),
                    group.line,
                )
            )
        for rule in group.rules:
            if rule.allow or rule.pattern != "/":
                continue
            if "*" in group.agents:
                issues.append(
                    Issue(
                        "high",
                        "whole-site-block",
                        "'Disallow: /' blocks every path for every crawler",
                        rule.line,
                    )
                )
            else:
                issues.append(
                    Issue(
                        "medium",
                        "agent-site-block",
                        "'Disallow: /' blocks every path for {0}".format(", ".join(group.agents)),
                        rule.line,
                    )
                )
        pairs = {(rule.allow, rule.pattern) for rule in group.rules}
        for allow, pattern in pairs:
            if not allow:
                continue
            if (False, pattern) in pairs:
                issues.append(
                    Issue(
                        "low",
                        "redundant-allow",
                        "'Allow: {0}' cancels the 'Disallow: {0}' beside it".format(pattern),
                        group.line,
                    )
                )

    issues.sort(key=lambda issue: (-SEVERITY_RANK[issue.severity], issue.line))
    return Robots(source, size, groups, sitemaps, issues, truncated)


def split_pattern(pattern):
    """Split a robots.txt pattern into its body and whether it is end-anchored.

    Consecutive wildcards are collapsed, so ``/a**b`` and ``/a*b`` behave the same
    and a pattern cannot ask the matcher to do repeated work.
    """
    anchored = pattern.endswith("$")
    body = pattern[:-1] if anchored else pattern
    if "*" in body:
        collapsed = []
        previous_star = False
        for char in body:
            if char == "*":
                if previous_star:
                    continue
                previous_star = True
            else:
                previous_star = False
            collapsed.append(char)
        body = "".join(collapsed)
    return body, anchored


def glob_match(pattern, text):
    """Wildcard match in one pass: '*' matches any run, every other character is literal.

    This is a hand-written matcher on purpose. Turning patterns into regular
    expressions lets an attacker (or a careless rule) hand the regex engine a
    pattern like ``/*a*a*a*...b`` that backtracks catastrophically; here the work
    is bounded by ``len(pattern) * len(text)`` with no backtracking stack.
    """
    p = t = 0
    star = -1
    mark = 0
    n, m = len(pattern), len(text)
    while t < m:
        if p < n and pattern[p] == text[t]:
            p += 1
            t += 1
        elif p < n and pattern[p] == "*":
            star = p
            p += 1
            mark = t
        elif star >= 0:
            p = star + 1
            mark += 1
            t = mark
        else:
            return False
    while p < n and pattern[p] == "*":
        p += 1
    return p == n


def path_matches(pattern, path):
    """Does this robots.txt pattern match this path? A missing '$' means a prefix match."""
    body, anchored = split_pattern(pattern)
    if len(path) > MAX_PATH:
        path = path[:MAX_PATH]
    if not anchored:
        body = body + "*"
    return glob_match(body, path)


def match_length(agent_token, agent):
    """How specifically an agent token matches this crawler; -1 means no match."""
    token = agent_token.strip().lower()
    if token == "*":
        return 0
    if token and token in agent.strip().lower():
        return len(token)
    return -1


def select_groups(groups, agent):
    """The groups that apply to this crawler: the most specific agent wins."""
    best = -1
    for group in groups:
        for token in group.agents:
            best = max(best, match_length(token, agent))
    if best < 0:
        return []
    return [
        group
        for group in groups
        if any(match_length(token, agent) == best for token in group.agents)
    ]


def normalise_path(path):
    """Turn a path, a URL or a bare path into the '/path?query' form rules match."""
    path = (path or "").strip()
    if "://" in path:
        parts = urlsplit(path)
        path = parts.path or "/"
        if parts.query:
            path = path + "?" + parts.query
    if not path.startswith("/"):
        path = "/" + path
    return path


def evaluate(rules, path):
    """Longest matching pattern wins; on a tie Allow wins. Returns (allowed, rule)."""
    best = None
    for rule in rules:
        if not path_matches(rule.pattern, path):
            continue
        if best is None or len(rule.pattern) > len(best.pattern):
            best = rule
        elif len(rule.pattern) == len(best.pattern) and rule.allow and not best.allow:
            best = rule
    if best is None:
        return True, None
    return best.allow, best


def test_paths(report, agent, paths):
    """Evaluate every requested path for this agent."""
    groups = select_groups(report.groups, agent)
    rules = [rule for group in groups for rule in group.rules]
    results = []
    for raw in paths:
        path = normalise_path(raw)
        allowed, rule = evaluate(rules, path)
        results.append(
            {
                "path": path,
                "agent": agent,
                "allowed": allowed,
                "rule": rule.label() if rule else None,
                "line": rule.line if rule else None,
            }
        )
    return results


def human_size(count):
    if count < 1024:
        return "{0} B".format(count)
    if count < 1024 * 1024:
        return "{0:.1f} KB".format(count / 1024.0)
    return "{0:.1f} MB".format(count / (1024.0 * 1024.0))


def plural(count, word):
    return "{0} {1}{2}".format(count, word, "" if count == 1 else "s")


def text_report(report, agent, tests):
    """Render the human-readable report."""
    out = []
    out.append(
        "{0} - {1}, {2}, {3}, {4}".format(
            report.source,
            human_size(report.size),
            plural(len(report.groups), "group"),
            plural(report.rule_count, "rule"),
            plural(len(report.sitemaps), "sitemap"),
        )
    )
    out.append("")
    out.append("Groups")
    out.append("  {0:<28} {1:>5}  {2}".format("agent", "rules", "crawl-delay"))
    for group in report.groups:
        delay = "-" if group.crawl_delay is None else "{0:g}".format(group.crawl_delay)
        out.append(
            "  {0:<28} {1:>5}  {2}".format(", ".join(group.agents)[:28], len(group.rules), delay)
        )
    if report.sitemaps:
        out.append("")
        out.append("Sitemaps")
        for entry in report.sitemaps:
            out.append("  {0}".format(entry["url"]))
    out.append("")
    if report.issues:
        out.append("Findings")
        for issue in report.issues:
            where = " (line {0})".format(issue.line) if issue.line else ""
            out.append("  {0:<7} {1}{2}".format(issue.severity.upper(), issue.message, where))
    else:
        out.append("Findings")
        out.append("  none - the file parses cleanly")
    if tests:
        out.append("")
        out.append("Allowance test (agent: {0})".format(agent))
        for result in tests:
            verdict = "ALLOWED" if result["allowed"] else "BLOCKED"
            if result["rule"]:
                why = "{0} (line {1})".format(result["rule"], result["line"])
            else:
                why = "no rule matched"
            out.append("  {0:<7} {1:<26} {2}".format(verdict, result["path"], why))
    return "\n".join(out)


def exit_code(report, tests, fail_on):
    worst = max((SEVERITY_RANK[issue.severity] for issue in report.issues), default=0)
    if worst >= FAIL_THRESHOLD[fail_on]:
        return 1
    if any(not result["allowed"] for result in tests):
        return 1
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="robots",
        description="Parse a robots.txt, report what is wrong, and test paths against it.",
        epilog="Exit codes: 0 clean, 1 findings at or above --fail-on or a blocked path, "
        "2 unreadable input or bad arguments.",
    )
    parser.add_argument(
        "source", nargs="?", default="-", help="robots.txt file, or - to read stdin (default)"
    )
    parser.add_argument(
        "-a",
        "--agent",
        default="*",
        help="crawler to test as, e.g. Googlebot (default: * any unnamed crawler)",
    )
    parser.add_argument(
        "-t",
        "--test",
        action="append",
        default=[],
        metavar="PATH",
        help="path or URL to test; repeat for more than one",
    )
    parser.add_argument("--json", action="store_true", help="print a machine-readable report")
    parser.add_argument(
        "--fail-on",
        choices=sorted(FAIL_THRESHOLD),
        default="high",
        help="lowest finding severity that makes the exit code 1 (default: high)",
    )
    args = parser.parse_args(argv)

    try:
        text, label, size = read_source(args.source)
    except InputError as exc:
        print("robots: {0}".format(exc), file=sys.stderr)
        return 2

    report = parse(text, label, size)
    tests = test_paths(report, args.agent, args.test)

    if args.json:
        print(json.dumps(report.as_dict(args.agent, tests), indent=2))
    else:
        print(text_report(report, args.agent, tests))
    return exit_code(report, tests, args.fail_on)


if __name__ == "__main__":
    sys.exit(main())
