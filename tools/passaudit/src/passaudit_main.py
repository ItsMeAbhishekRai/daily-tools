"""passaudit - how strong is this password, and why."""
from __future__ import annotations

import argparse
import math
import re
import sys

COMMON = {
    "password", "123456", "12345678", "qwerty", "abc123", "letmein", "welcome",
    "monkey", "dragon", "iloveyou", "admin", "login", "passw0rd", "sunshine",
    "princess", "football", "charlie", "aa123456", "qwerty123", "1q2w3e4r",
    "password1", "password123", "hunter2", "trustno1", "master", "shadow",
}
SEQUENCES = ("0123456789", "abcdefghijklmnopqrstuvwxyz", "qwertyuiop", "asdfghjkl", "zxcvbnm")


def charset_size(password: str) -> int:
    """How many characters an attacker has to choose from."""
    size = 0
    if re.search(r"[a-z]", password):
        size += 26
    if re.search(r"[A-Z]", password):
        size += 26
    if re.search(r"[0-9]", password):
        size += 10
    if re.search(r"[^A-Za-z0-9]", password):
        size += 33
    return size


def entropy(password: str) -> float:
    """Bits of entropy if the password were fully random over its character set.

    DT-20261215-036: repetition and sequences are not random draws, so the figure
    is capped by the number of distinct characters actually used. Twelve copies of
    "a" used to score 56.4 bits and "fair".
    """
    size = charset_size(password)
    if size <= 1 or not password:
        return 0.0
    bits = len(password) * math.log(size, 2)
    if has_repeat(password) or has_sequence(password):
        # A run of repeats or a keyboard/alphabet sequence is not a random draw.
        bits = min(bits, len(set(password)) * math.log(size, 2), 30.0)
    return round(bits, 1)


def has_sequence(password: str) -> bool:
    lowered = password.lower()
    for run in SEQUENCES:
        for index in range(len(run) - 2):
            chunk = run[index:index + 3]
            if chunk in lowered or chunk[::-1] in lowered:
                return True
    return False


def has_repeat(password: str) -> bool:
    return bool(re.search(r"(.)\1{2,}", password))


def audit(password: str) -> dict:
    """Score a password 0-4 with the reasons, not just a number."""
    issues = []
    advice = []
    bits = entropy(password)

    if len(password) < 8:
        issues.append("shorter than 8 characters")
        advice.append("aim for 16 characters or a six word passphrase")
    elif len(password) < 12:
        issues.append("shorter than 12 characters")
        advice.append("add a few more characters - length helps more than symbols")

    if password.lower() in COMMON:
        issues.append("it is one of the most common passwords in the world")
        advice.append("choose something that is not on any wordlist")
    if charset_size(password) <= 26:
        issues.append("only lowercase letters")
        advice.append("mix in digits, capitals or symbols")
    if has_repeat(password):
        issues.append("a character repeats three times or more")
        advice.append("avoid runs like aaa or 111")
    if has_sequence(password):
        issues.append("contains a keyboard or alphabet sequence")
        advice.append("avoid qwerty, abc and 123 runs")

    score = 0
    if bits >= 30:
        score = 1
    if bits >= 50:
        score = 2
    if bits >= 70:
        score = 3
    if bits >= 90:
        score = 4
    if password.lower() in COMMON:
        score = 0
    elif has_repeat(password) or has_sequence(password):
        # DT-20261215-036: a repeated or sequential pattern is not "fair".
        score = min(score, 1)
    elif issues:
        score = min(score, 2)
    if len(password) < 8:
        score = min(score, 1)

    labels = {0: "very weak", 1: "weak", 2: "fair", 3: "strong", 4: "very strong"}
    return {
        "score": score,
        "verdict": labels[score],
        "entropy_bits": bits,
        "entropy_is_upper_bound": True,
        "length": len(password),
        "charset": charset_size(password),
        "issues": issues,
        "advice": advice,
    }


def render(result: dict) -> str:
    bar = "#" * result["score"] + "-" * (4 - result["score"])
    lines = [
        "verdict   {0}  [{1}]".format(result["verdict"], bar),
        "entropy   {0} bits over {1} characters (upper bound)".format(
            result["entropy_bits"], result["length"]),
        "charset   {0} possible characters".format(result["charset"]),
    ]
    if result["issues"]:
        lines.append("")
        lines.append("WHY IT LOSES POINTS")
        for issue in result["issues"]:
            lines.append("  - " + issue)
    if result["advice"]:
        lines.append("")
        lines.append("WHAT TO DO")
        for tip in result["advice"]:
            lines.append("  - " + tip)
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="passaudit",
        description="Score a password and explain every point it lost. Runs offline.",
    )
    parser.add_argument(
        "password", nargs="?",
        help="the password to check. Visible in the process list and shell history; "
             "requires --allow-argv. Prefer --stdin.")
    parser.add_argument(
        "--stdin", action="store_true",
        help="read the password from stdin (recommended, and the default when no "
             "argument is given)")
    parser.add_argument(
        "--allow-argv", action="store_true",
        help="accept the password as a command-line argument (not recommended: it "
             "is readable by other users and kept in your shell history)")
    parser.add_argument("--json", action="store_true", help="print JSON")
    parser.add_argument("--version", action="version", version="passaudit 0.1.0")
    args = parser.parse_args(argv)

    # DT-20261215-037: the password is never echoed and never logged.
    if args.password is not None and not args.stdin:
        if not args.allow_argv:
            print(
                "passaudit: a password on the command line is visible to other users "
                "(/proc/<pid>/cmdline) and stays in your shell history.\n"
                "  Use --stdin, or pass --allow-argv if you accept that.",
                file=sys.stderr)
            return 2
        print("passaudit: warning: this password is visible in the process list",
              file=sys.stderr)
        password = args.password
    else:
        try:
            password = sys.stdin.readline().rstrip("\n")
        except (OSError, ValueError):
            password = ""
    if not password:
        print("passaudit: give a password, or use --stdin", file=sys.stderr)
        return 2

    result = audit(password)
    if args.json:
        import json

        print(json.dumps(result, indent=2))
    else:
        print(render(result))
    return 1 if result["score"] <= 1 else 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
