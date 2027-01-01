"""aierror - explain a stack trace in plain language, locally.

Reads a Python traceback, a Node/JavaScript stack trace or a Java stack trace
and says what the error is, which line in *your* code raised it, and what
usually causes it. The explanations come from a built-in table, so no model is
downloaded, no API key is needed and nothing leaves the machine.

Nothing is fetched and nothing is written: the text you pass in is the only
thing this tool reads.
"""
from __future__ import annotations

import argparse
import json
import re
import sys

VERSION = "0.1.0"

# Resource bounds. The input is read through a cap, so a multi-gigabyte log
# cannot exhaust memory, and every stored string is trimmed.
MAX_BYTES = 2 * 1024 * 1024
MAX_KIND = 200
MAX_MESSAGE = 1000
MAX_FRAMES = 500
SHOWN_FRAMES = 5

# --- Python tracebacks ------------------------------------------------------

PY_START = "Traceback (most recent call last):"
PY_CHAIN_MARKERS = (
    "During handling of the above exception",
    "The above exception was the direct cause",
)
PY_FRAME = re.compile(
    r'^\s*File "(?P<file>[^"]+)", line (?P<line>\d+)(?:, in (?P<func>.+?))?\s*$'
)
PY_ERROR = re.compile(r"^(?P<kind>[A-Za-z_][\w.]*)(?::\s?(?P<msg>.*))?$")
PY_KIND_SUFFIXES = (
    "Error", "Exception", "Warning", "Interrupt", "Exit", "Iteration", "Group",
)

# --- JavaScript / Node stack traces ----------------------------------------

JS_FRAME = re.compile(
    r"^\s+at\s+(?:(?P<func>.+?)\s+\()?(?P<file>.+):(?P<line>\d+):(?P<col>\d+)\)?\s*$"
)
JS_ERROR = re.compile(
    r"^(?:Uncaught\s+)?(?P<kind>[A-Za-z_$][\w$]*(?:Error|Exception))(?::\s?(?P<msg>.*))?$"
)

# --- Java stack traces ------------------------------------------------------

JAVA_HEADER = re.compile(
    r'^(?:Exception in thread "[^"]*"\s+)?'
    r"(?P<kind>(?:[A-Za-z_$][\w$]*\.)*[A-Za-z_$][\w$]*(?:Exception|Error|Throwable))"
    r"(?::\s?(?P<msg>.*))?$"
)
JAVA_FRAME = re.compile(
    r"^\s*at\s+(?P<func>[\w.$<>/]+)\((?P<file>[^():]+)(?::(?P<line>\d+))?\)\s*$"
)
JAVA_CAUSED = re.compile(
    r"^Caused by:\s*(?P<kind>(?:[A-Za-z_$][\w$]*\.)*[A-Za-z_$][\w$]*)(?::\s?(?P<msg>.*))?$"
)
JAVA_LIBRARY_PREFIXES = ("java.", "javax.", "jdk.", "sun.", "com.sun.", "kotlin.")

# --- What the common errors mean -------------------------------------------

EXPLANATIONS = {
    "python": {
        "AttributeError": {
            "means": "The code asked an object for an attribute or method it does not have.",
            "causes": [
                "the object is None or is not the type you expected",
                "a typo in the attribute name",
                "the attribute exists only on some instances of the class",
            ],
            "tries": [
                "print type(obj) just before the failing line",
                "check the spelling against dir(obj) or the library docs",
                "confirm the value is not None before using it",
            ],
        },
        "TypeError": {
            "means": "A value of the wrong type was used, or a call got the wrong number of arguments.",
            "causes": [
                "None or a string where a number or a list was expected",
                "a missing or extra argument in a call",
                "calling something that is not callable, for example None()",
            ],
            "tries": [
                "print the type of each value on that line",
                "check the call signature, or the order of the arguments",
                "convert explicitly, for example int(text) or str(number)",
            ],
        },
        "ValueError": {
            "means": "The type was right but the value was not acceptable.",
            "causes": [
                "int('abc') or float('') was called on text that is not a number",
                "unpacking a sequence into the wrong number of names",
                "a number or date in an unexpected format, such as '1,250'",
            ],
            "tries": [
                "log the offending value before converting it",
                "validate or strip the input first",
                "catch ValueError and report which value failed",
            ],
        },
        "KeyError": {
            "means": "A dictionary lookup used a key that is not in the dictionary.",
            "causes": [
                "the key is missing, or spelled differently from the data",
                "the data came from JSON or a config where the field is optional",
                "the dictionary was changed while it was being iterated",
            ],
            "tries": [
                "use d.get(key, default) or check 'key in d' first",
                "print list(d) to see the keys that are actually there",
                "check the field name in the source data",
            ],
        },
        "IndexError": {
            "means": "A list, tuple or string was indexed past its end.",
            "causes": [
                "the sequence is empty, or the index is off by one",
                "the code assumes more items than the input has",
            ],
            "tries": [
                "check len(seq) before indexing",
                "use enumerate() or iterate over the sequence directly",
                "slice instead of indexing, so a short input is harmless",
            ],
        },
        "FileNotFoundError": {
            "means": "The path you opened does not exist.",
            "causes": [
                "a relative path resolved against a different working directory",
                "a typo, or a missing file extension",
                "the file is expected to be created earlier in the script",
            ],
            "tries": [
                "print os.getcwd() and the absolute path you are opening",
                "anchor the path with pathlib.Path(__file__).parent",
                "list the folder to confirm the exact file name",
            ],
        },
        "PermissionError": {
            "means": "The operating system refused access to the file or directory.",
            "causes": [
                "the file belongs to another user or is read-only",
                "the script is writing into a system directory",
                "the execute bit is missing on the file or a parent directory",
            ],
            "tries": [
                "check the permissions with ls -l",
                "write to your home directory or a temp directory instead",
                "fix ownership or mode rather than running with sudo",
            ],
        },
        "ModuleNotFoundError": {
            "means": "Python cannot import a module that is not installed or not on sys.path.",
            "causes": [
                "the package was never installed (pip install ...)",
                "a different virtual environment than the one you installed into",
                "a local file shadows the package name, for example json.py",
            ],
            "tries": [
                "run python -m pip show <package> to see where it is",
                "check that which python matches the environment you installed into",
                "rename any local file that shares a library's name",
            ],
        },
        "ImportError": {
            "means": "An import failed: a name is missing from a module, or the import is circular.",
            "causes": [
                "the name in 'from x import y' does not exist in x",
                "two modules import each other at the top level",
                "an optional dependency is not installed",
            ],
            "tries": [
                "check the exact name in the module's documentation",
                "move one of the imports inside the function to break a cycle",
            ],
        },
        "NameError": {
            "means": "A name was used before it was assigned or imported.",
            "causes": [
                "a typo in the variable name",
                "the variable is only defined inside one branch of an if or for",
                "a missing import",
            ],
            "tries": [
                "check the spelling against where the value is set",
                "assign a default before the branch",
                "add the missing import",
            ],
        },
        "UnboundLocalError": {
            "means": "A local variable was read before it was assigned in this function.",
            "causes": [
                "the variable is assigned somewhere in the function, but not on this path",
                "the code meant to modify a global and needs a return value instead",
            ],
            "tries": [
                "assign a default at the top of the function",
                "return the new value instead of mutating a global",
            ],
        },
        "ZeroDivisionError": {
            "means": "A division or modulo used zero as the divisor.",
            "causes": [
                "a count or total is zero, for example dividing by len(items) on an empty list",
                "the divisor comes from user input or a file and was not checked",
            ],
            "tries": [
                "guard the division: if divisor: ...",
                "return 0 or skip the row when the divisor is zero",
            ],
        },
        "RecursionError": {
            "means": "A function called itself too many times and ran out of stack.",
            "causes": [
                "a missing or unreachable base case",
                "recursion over a cyclic data structure",
            ],
            "tries": [
                "make sure the base case is reachable and the input shrinks each call",
                "use an explicit stack or a seen set to break cycles",
            ],
        },
        "AssertionError": {
            "means": "An assert statement failed, so a check you wrote caught bad state.",
            "causes": [
                "the invariant the assert describes is actually broken",
                "asserts are removed by python -O, so they are not a runtime check",
            ],
            "tries": [
                "print the values named in the assert at that line",
                "use an if/raise for checks that must run in production",
            ],
        },
        "JSONDecodeError": {
            "means": "The text is not valid JSON.",
            "causes": [
                "an empty file, or an HTML error page where JSON was expected",
                "a trailing comma, single quotes, or another non-JSON habit",
                "log lines mixed into the file",
            ],
            "tries": [
                "print the first 200 characters of the text before parsing",
                "check the HTTP status or file size before json.loads",
            ],
        },
        "StopIteration": {
            "means": "next() was called on an iterator that has no more items.",
            "causes": [
                "more next() calls than there are items",
                "an empty generator or a filter that removed everything",
            ],
            "tries": [
                "use next(it, default) or a for loop instead",
            ],
        },
        "TimeoutError": {
            "means": "An operation did not finish in the time allowed.",
            "causes": [
                "a slow network or remote host",
                "the timeout is set too low for the work",
            ],
            "tries": [
                "log how long the step took before it timed out",
                "raise the timeout, or retry with backoff",
            ],
        },
        "MemoryError": {
            "means": "The process ran out of memory.",
            "causes": [
                "a very large file or result was loaded into memory at once",
                "an unbounded loop keeps appending to a list",
            ],
            "tries": [
                "read the file line by line or in chunks",
                "use a generator instead of building a full list",
            ],
        },
        "OSError": {
            "means": "An operating-system call failed.",
            "causes": [
                "disk full, path too long, permission denied, or a device error",
            ],
            "tries": [
                "read the message: it names the failing path and the reason",
            ],
        },
        "SyntaxError": {
            "means": "Python could not parse the file.",
            "causes": [
                "a missing colon, bracket or quote",
                "mixing tabs and spaces",
                "an older Python than the syntax needs",
            ],
            "tries": [
                "the caret points at the first bad token; check the line above it too",
                "run python -m py_compile on the file",
            ],
        },
        "IndentationError": {
            "means": "A line is indented differently from the block around it.",
            "causes": [
                "mixed tabs and spaces",
                "a block that was not indented after a colon",
            ],
            "tries": [
                "rewrite the block with four spaces per level",
                "run python -m py_compile on the file",
            ],
        },
        "KeyboardInterrupt": {
            "means": "The run was stopped with Ctrl+C. This is not a bug in the code.",
            "causes": [],
            "tries": [
                "re-run if the stop was accidental",
            ],
        },
    },
    "javascript": {
        "TypeError": {
            "means": "A value was used as if it were a different type, or an object was undefined or null.",
            "causes": [
                "'Cannot read properties of undefined' means the object is missing at that point",
                "an await was forgotten, so the value is a Promise instead of its result",
                "a function was called on the wrong object, or a value is not a function",
            ],
            "tries": [
                "log the object on the line before it is read",
                "use optional chaining obj?.prop and find where the value should come from",
                "if the value is async, check that it was awaited",
            ],
        },
        "ReferenceError": {
            "means": "A variable was used before it was declared, or it is out of scope.",
            "causes": [
                "a typo in the variable name",
                "using a let/const variable before its declaration",
                "a missing import or require",
            ],
            "tries": [
                "check the name against where it is declared",
                "move the declaration above its first use",
            ],
        },
        "SyntaxError": {
            "means": "The code or JSON could not be parsed.",
            "causes": [
                "a missing bracket, brace or quote",
                "JSON.parse on text that is not valid JSON",
            ],
            "tries": [
                "check the reported position, and the line above it",
                "if this is JSON.parse, print the text first",
            ],
        },
        "RangeError": {
            "means": "A number is outside the range the operation allows.",
            "causes": [
                "a negative or huge length passed to new Array()",
                "recursion too deep for the call stack",
            ],
            "tries": [
                "check the length or index argument",
                "add a base case to the recursion",
            ],
        },
    },
    "java": {
        "NullPointerException": {
            "means": "A method or field was used on a null reference.",
            "causes": [
                "a lookup, optional field or array element that can be null",
                "a method that returns null on error",
                "a field that was never initialised",
            ],
            "tries": [
                "find which expression on the failing line is null",
                "trace where that value should have been set",
                "guard with Objects.requireNonNull or Optional",
            ],
        },
        "ArrayIndexOutOfBoundsException": {
            "means": "An array index is below zero or past the end of the array.",
            "causes": [
                "an off-by-one loop, for example i <= array.length",
                "an empty array, or an index read from input",
            ],
            "tries": [
                "loop with i < array.length",
                "log the index and the array length before the access",
            ],
        },
        "NumberFormatException": {
            "means": "A string could not be parsed as a number.",
            "causes": [
                "an empty or blank string",
                "grouped digits such as 1,00,000, or a decimal in an integer field",
            ],
            "tries": [
                "trim and validate the string before Integer.parseInt",
                "strip separators before parsing",
            ],
        },
        "ClassNotFoundException": {
            "means": "A class needed at run time is not on the classpath.",
            "causes": [
                "a missing jar or dependency",
                "a wrong package or class name in the configuration",
            ],
            "tries": [
                "check the build tool's dependency list and the runtime classpath",
                "check the spelling of the class name",
            ],
        },
        "IllegalArgumentException": {
            "means": "A method was passed an argument it does not accept.",
            "causes": [
                "a null or out-of-range value from input or configuration",
            ],
            "tries": [
                "read the message, which usually names the argument",
                "validate the value at the boundary where it enters the program",
            ],
        },
        "IllegalStateException": {
            "means": "A method was called while the object was in the wrong state.",
            "causes": [
                "calling next() on an iterator that has no more items",
                "using a resource after it was closed",
            ],
            "tries": [
                "check the state the object is in before the call",
                "check the hasNext()/closed conditions",
            ],
        },
        "ConcurrentModificationException": {
            "means": "A collection was changed while it was being iterated.",
            "causes": [
                "removing from a list inside a for-each loop",
                "another thread modifying the same collection",
            ],
            "tries": [
                "use Iterator.remove() or removeIf()",
                "collect what to remove, then remove it after the loop",
            ],
        },
    },
}

FALLBACK = {
    "means": "Not one of the common built-in errors this tool has a note for, so read the message above.",
    "causes": [
        "the message names the value, key or file that failed",
    ],
    "tries": [
        "look up the exception class name in the language's documentation",
        "print the values used on the failing line just before it runs",
    ],
}


def short_kind(kind: str) -> str:
    """The class name without its module or package prefix."""
    return kind.rsplit(".", 1)[-1] if kind else ""


def looks_like_python_exception(kind: str) -> bool:
    """True for a name that is shaped like a Python exception class."""
    return short_kind(kind).endswith(PY_KIND_SUFFIXES)


def parse_python(lines):
    """Collect the exception blocks of a Python traceback, oldest first."""
    blocks = []
    frames = []
    for raw in lines:
        line = raw.rstrip("\r\n")
        if line.strip() == PY_START:
            frames = []
            continue
        found = PY_FRAME.match(line)
        if found:
            frames.append({
                "file": found.group("file")[:MAX_KIND],
                "line": int(found.group("line")),
                "function": (found.group("func") or "").strip()[:MAX_KIND] or None,
                "column": None,
            })
            continue
        if not line or line[0].isspace():
            continue
        if line.startswith(PY_CHAIN_MARKERS):
            continue
        found = PY_ERROR.match(line)
        if found and looks_like_python_exception(found.group("kind")):
            blocks.append({
                "kind": found.group("kind")[:MAX_KIND],
                "message": (found.group("msg") or "").strip()[:MAX_MESSAGE],
                "frames": frames,
            })
            frames = []
    return blocks


def parse_javascript(lines):
    """Collect the error blocks of a Node or browser stack trace, oldest first."""
    blocks = []
    current = None
    for raw in lines:
        line = raw.rstrip("\r\n")
        found = JS_FRAME.match(line)
        if found:
            if current is None:
                current = {"kind": "", "message": "", "frames": []}
                blocks.append(current)
            current["frames"].append({
                "file": found.group("file").strip()[:MAX_KIND],
                "line": int(found.group("line")),
                "function": (found.group("func") or "").strip()[:MAX_KIND] or None,
                "column": int(found.group("col")),
            })
            continue
        if not line or line[0].isspace():
            continue
        found = JS_ERROR.match(line)
        if found:
            current = {
                "kind": found.group("kind")[:MAX_KIND],
                "message": (found.group("msg") or "").strip()[:MAX_MESSAGE],
                "frames": [],
            }
            blocks.append(current)
    return [block for block in blocks if block["kind"]]


def parse_java(lines):
    """Collect the exception blocks of a Java stack trace, thrown error first."""
    blocks = []
    current = None
    for raw in lines:
        line = raw.rstrip("\r\n")
        found = JAVA_CAUSED.match(line)
        if found:
            current = {
                "kind": found.group("kind")[:MAX_KIND],
                "message": (found.group("msg") or "").strip()[:MAX_MESSAGE],
                "frames": [],
            }
            blocks.append(current)
            continue
        found = JAVA_FRAME.match(line)
        if found:
            if current is None:
                current = {"kind": "", "message": "", "frames": []}
                blocks.append(current)
            current["frames"].append({
                "file": found.group("file")[:MAX_KIND],
                "line": int(found.group("line")) if found.group("line") else None,
                "function": found.group("func")[:MAX_KIND],
                "column": None,
            })
            continue
        if not line or line[0].isspace():
            continue
        found = JAVA_HEADER.match(line)
        if found:
            current = {
                "kind": found.group("kind")[:MAX_KIND],
                "message": (found.group("msg") or "").strip()[:MAX_MESSAGE],
                "frames": [],
            }
            blocks.append(current)
    return [block for block in blocks if block["kind"]]


def detect_language(text: str):
    """Which of the three supported stack-trace shapes the text holds."""
    lines = text.splitlines()
    if PY_START in text or any(PY_FRAME.match(line) for line in lines):
        return "python"
    if "Exception in thread" in text or any(JAVA_FRAME.match(line) for line in lines):
        return "java"
    if any(JS_FRAME.match(line) for line in lines):
        return "javascript"
    return None


def is_user_code(path: str, language: str, function=None) -> bool:
    """True when a frame is in the caller's own code rather than a library."""
    if language == "python":
        if not path:
            return False
        normal = path.replace("\\", "/")
        markers = ("/site-packages/", "/dist-packages/", "/lib/python", "/lib64/python", "<frozen")
        return not any(marker in normal for marker in markers)
    if language == "javascript":
        normal = (path or "").replace("\\", "/")
        if not normal:
            return False
        if normal.startswith("node:") or "/node_modules/" in normal or normal.startswith("internal/"):
            return False
        return True
    if language == "java":
        name = function or ""
        return not name.startswith(JAVA_LIBRARY_PREFIXES)
    return True


def parse(text: str):
    """Parse a stack trace into a report dict, or None when there is none.

    Python and JavaScript report the last exception as the thrown one; Java
    reports the first block as the thrown exception and the 'Caused by' blocks
    as the chain below it.
    """
    if not text or not text.strip():
        return None
    lines = text.splitlines()
    language = detect_language(text)
    if language == "python":
        blocks = parse_python(lines)
        primary, earlier = (blocks[-1], blocks[:-1]) if blocks else (None, [])
    elif language == "java":
        blocks = parse_java(lines)
        primary, earlier = (blocks[0], blocks[1:]) if blocks else (None, [])
    elif language == "javascript":
        blocks = parse_javascript(lines)
        primary, earlier = (blocks[-1], blocks[:-1]) if blocks else (None, [])
    else:
        return None
    if primary is None:
        return None

    frames = list(primary["frames"])
    if language == "python":
        # Python prints the outermost frame first; every other format prints
        # the innermost first, so flip it once and keep the model uniform.
        frames.reverse()
    frames = frames[:MAX_FRAMES]
    for frame in frames:
        frame["yours"] = is_user_code(frame["file"], language, frame.get("function"))

    location = next((frame for frame in frames if frame["yours"]), frames[0] if frames else None)
    return {
        "language": language,
        "kind": primary["kind"],
        "kind_short": short_kind(primary["kind"]),
        "message": primary["message"],
        "frames": frames,
        "frame_count": len(frames),
        "your_frame_count": sum(1 for frame in frames if frame["yours"]),
        "location": location,
        "chain": [
            {
                "kind": block["kind"],
                "kind_short": short_kind(block["kind"]),
                "message": block["message"],
            }
            for block in earlier
        ],
    }


def explanation_for(report: dict) -> dict:
    """The plain-language note for the error, or the generic fallback."""
    table = EXPLANATIONS.get(report["language"], {})
    note = table.get(report["kind_short"])
    return note if note else FALLBACK


def render(report: dict, show_all: bool = False) -> str:
    """The human-readable report."""
    lines = []
    error = report["kind"] + (": " + report["message"] if report["message"] else "")
    lines.append("error:    " + error)
    lines.append("language: " + report["language"])

    location = report["location"]
    if location:
        where = location["file"]
        if location.get("line"):
            where += ":" + str(location["line"])
        if location.get("function"):
            where += " in " + location["function"]
        where += "  (your code)" if location["yours"] else "  (library code - no frame of your own)"
        lines.append("location: " + where)
    else:
        lines.append("location: no stack frames found in the input")
    lines.append("frames:   {0} total, {1} in your code".format(
        report["frame_count"], report["your_frame_count"]))
    if report["chain"]:
        lines.append("chain:    {0} earlier error{1}".format(
            len(report["chain"]), "" if len(report["chain"]) == 1 else "s"))

    note = explanation_for(report)
    lines.append("")
    lines.append("what it means")
    lines.append("  " + note["means"])
    if note["causes"]:
        lines.append("")
        lines.append("likely causes")
        for item in note["causes"]:
            lines.append("  - " + item)
    if note["tries"]:
        lines.append("")
        lines.append("what to try")
        for item in note["tries"]:
            lines.append("  - " + item)

    if report["chain"]:
        lines.append("")
        lines.append("earlier errors in the chain")
        for item in report["chain"]:
            text = item["kind"] + (": " + item["message"] if item["message"] else "")
            lines.append("  - " + text)

    frames = report["frames"] if show_all else report["frames"][:SHOWN_FRAMES]
    if frames:
        lines.append("")
        lines.append("stack (innermost first)")
        for index, frame in enumerate(frames, 1):
            name = frame.get("function") or "<module>"
            place = frame["file"] + (":" + str(frame["line"]) if frame.get("line") else "")
            tag = "yours" if frame["yours"] else "library"
            lines.append("  {0:>2}. {1}  [{2}]  {3}".format(index, name, tag, place))
        if len(report["frames"]) > len(frames):
            lines.append("  ... {0} more frame(s); use --all to see them".format(
                len(report["frames"]) - len(frames)))
    return "\n".join(lines)


def read_input(path, max_bytes: int = MAX_BYTES):
    """Read the text, bounded by max_bytes. Returns (text, was_truncated).

    The read stops at the cap, so a huge file cannot exhaust memory.
    """
    if path in (None, "-"):
        stream = getattr(sys.stdin, "buffer", sys.stdin)
        data = stream.read(max_bytes + 1)
        if isinstance(data, str):
            return data[:max_bytes], len(data) > max_bytes
    else:
        with open(path, "rb") as handle:
            data = handle.read(max_bytes + 1)
    text = data[:max_bytes].decode("utf-8", "replace")
    return text, len(data) > max_bytes


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="aierror",
        description="Explain a Python, JavaScript or Java stack trace in plain language, locally.",
    )
    parser.add_argument("file", nargs="?", help="traceback file to read (default: stdin)")
    parser.add_argument("--json", action="store_true", help="print the parsed report as JSON")
    parser.add_argument("--all", action="store_true", help="show every stack frame, not just the first five")
    parser.add_argument("--version", action="version", version="aierror " + VERSION)
    args = parser.parse_args(argv)

    try:
        text, truncated = read_input(args.file)
    except OSError as exc:
        print("aierror: {0}".format(exc), file=sys.stderr)
        return 2

    report = parse(text)
    if report is None:
        print("aierror: no Python, JavaScript or Java stack trace found in the input",
              file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(render(report, show_all=args.all))
    if truncated:
        print("aierror: input was larger than {0} bytes; only the first part was read".format(
            MAX_BYTES), file=sys.stderr)
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
