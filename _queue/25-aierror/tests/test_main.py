import io
import json
import pathlib
import sys

import pytest

import aierror_main as cli

PY_TRACE = '''Traceback (most recent call last):
  File "/srv/app/report.py", line 41, in <module>
    main()
  File "/srv/app/report.py", line 37, in main
    totals = load_totals("sales.csv")
  File "/srv/app/report.py", line 12, in load_totals
    return sum(int(row["amount"]) for row in rows)
ValueError: invalid literal for int() with base 10: '1,250'
'''

PY_CHAIN = '''Traceback (most recent call last):
  File "/srv/app/load.py", line 8, in read_config
    return data["timeout"]
KeyError: 'timeout'

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "/srv/app/load.py", line 14, in read_config
    raise RuntimeError("config is incomplete") from exc
RuntimeError: config is incomplete
'''

PY_LIBRARY = '''Traceback (most recent call last):
  File "/srv/app/main.py", line 5, in <module>
    requests.get("https://example.com")
  File "/usr/lib/python3.12/site-packages/requests/api.py", line 73, in get
    return request("get", url, params=params, **kwargs)
  File "/usr/lib/python3.12/site-packages/requests/api.py", line 59, in request
    return session.request(method=method, url=url, **kwargs)
requests.exceptions.ConnectionError: HTTPSConnectionPool(host='example.com'): Max retries exceeded
'''

PY_SYNTAX = '''  File "/srv/app/broken.py", line 1
    def oops(
             ^
SyntaxError: '(' was never closed
'''

PY_LIBRARY_ONLY = '''Traceback (most recent call last):
  File "/usr/lib/python3.12/json/decoder.py", line 355, in raw_decode
    raise JSONDecodeError("Expecting value", s, err.value) from None
json.decoder.JSONDecodeError: Expecting value: line 1 column 1 (char 0)
'''

JS_TRACE = '''TypeError: Cannot read properties of undefined (reading 'total')
    at renderInvoice (/srv/web/src/invoice.js:42:18)
    at async handler (/srv/web/src/routes.js:88:5)
    at async Object.<anonymous> (/srv/web/src/server.js:12:3)
'''

JS_LIBRARY = '''ReferenceError: fetchData is not defined
    at run (/srv/web/src/app.js:7:9)
    at processTicksAndRejections (node:internal/process/task_queues:95:5)
'''

JAVA_TRACE = '''Exception in thread "main" java.lang.NullPointerException: Cannot invoke "String.length()" because "name" is null
\tat com.example.Invoice.render(Invoice.java:42)
\tat com.example.App.main(App.java:12)
Caused by: java.lang.IllegalStateException: customer was not loaded
\tat com.example.Invoice.load(Invoice.java:18)
\tat com.example.App.main(App.java:10)
'''


def write(tmp_path, name, text):
    target = tmp_path / name
    target.write_text(text, encoding="utf-8")
    return target


# --- the happy path ---------------------------------------------------------

def test_python_traceback_is_parsed(tmp_path, capsys):
    path = write(tmp_path, "crash.log", PY_TRACE)
    assert cli.main([str(path)]) == 0
    out = capsys.readouterr().out
    assert "error:    ValueError: invalid literal for int() with base 10: '1,250'" in out
    assert "language: python" in out
    assert "location: /srv/app/report.py:12 in load_totals  (your code)" in out
    assert "frames:   3 total, 3 in your code" in out
    assert "what it means" in out
    assert "The type was right but the value was not acceptable." in out
    assert "likely causes" in out
    assert "what to try" in out


def test_parse_returns_structured_report():
    report = cli.parse(PY_TRACE)
    assert report["language"] == "python"
    assert report["kind"] == "ValueError"
    assert report["kind_short"] == "ValueError"
    assert report["frame_count"] == 3
    assert report["frames"][0]["file"] == "/srv/app/report.py"
    assert report["frames"][0]["line"] == 12
    assert report["frames"][0]["function"] == "load_totals"
    assert report["location"]["line"] == 12
    assert report["location"]["yours"] is True
    assert report["chain"] == []


def test_innermost_frame_is_the_location():
    report = cli.parse(PY_TRACE)
    # frames are innermost first, so the first frame is the failing line
    assert report["frames"][0]["line"] == 12
    assert report["frames"][-1]["function"] == "<module>"
    assert report["location"]["function"] == "load_totals"


def test_chained_exceptions_are_listed():
    report = cli.parse(PY_CHAIN)
    assert report["kind"] == "RuntimeError"
    assert report["message"] == "config is incomplete"
    assert [item["kind"] for item in report["chain"]] == ["KeyError"]
    assert report["chain"][0]["message"] == "'timeout'"
    out = cli.render(report)
    assert "chain:    1 earlier error" in out
    assert "earlier errors in the chain" in out
    assert "- KeyError: 'timeout'" in out


def test_library_frames_are_skipped_for_the_location():
    report = cli.parse(PY_LIBRARY)
    assert report["language"] == "python"
    assert report["frame_count"] == 3
    assert report["your_frame_count"] == 1
    assert report["location"]["file"] == "/srv/app/main.py"
    assert report["location"]["line"] == 5


def test_library_only_trace_falls_back_to_the_innermost_frame():
    report = cli.parse(PY_LIBRARY_ONLY)
    assert report["kind_short"] == "JSONDecodeError"
    assert report["your_frame_count"] == 0
    assert report["location"]["yours"] is False
    out = cli.render(report)
    assert "(library code - no frame of your own)" in out
    assert "The text is not valid JSON." in out


def test_syntax_error_traceback():
    report = cli.parse(PY_SYNTAX)
    assert report["kind_short"] == "SyntaxError"
    assert report["frames"][0]["function"] is None
    assert report["frames"][0]["line"] == 1
    assert "Python could not parse the file." in cli.render(report)


def test_javascript_trace():
    report = cli.parse(JS_TRACE)
    assert report["language"] == "javascript"
    assert report["kind"] == "TypeError"
    assert report["message"] == "Cannot read properties of undefined (reading 'total')"
    assert report["frames"][0]["file"] == "/srv/web/src/invoice.js"
    assert report["frames"][0]["line"] == 42
    assert report["frames"][0]["column"] == 18
    assert report["frames"][0]["function"] == "renderInvoice"
    assert report["location"]["function"] == "renderInvoice"
    assert "A value was used as if it were a different type" in cli.render(report)


def test_javascript_node_internal_frame_is_library():
    report = cli.parse(JS_LIBRARY)
    assert report["your_frame_count"] == 1
    assert report["frames"][1]["yours"] is False
    assert report["location"]["file"] == "/srv/web/src/app.js"


def test_java_trace_with_caused_by():
    report = cli.parse(JAVA_TRACE)
    assert report["language"] == "java"
    assert report["kind"] == "java.lang.NullPointerException"
    assert report["kind_short"] == "NullPointerException"
    assert report["frames"][0]["file"] == "Invoice.java"
    assert report["frames"][0]["line"] == 42
    assert report["frames"][0]["function"] == "com.example.Invoice.render"
    assert report["location"]["line"] == 42
    assert [item["kind_short"] for item in report["chain"]] == ["IllegalStateException"]
    out = cli.render(report)
    assert "A method or field was used on a null reference." in out
    assert "Caused by" not in out  # rendered as a chain entry, not raw text
    assert "- java.lang.IllegalStateException: customer was not loaded" in out


def test_java_library_frame_is_not_yours():
    text = ("java.lang.RuntimeException: boom\n"
            "\tat java.base/java.util.ArrayList.forEach(ArrayList.java:1596)\n"
            "\tat com.example.App.run(App.java:9)\n")
    report = cli.parse(text)
    assert report["location"]["file"] == "App.java"
    assert report["frames"][0]["yours"] is False


# --- output modes -----------------------------------------------------------

def test_json_output_is_valid(tmp_path, capsys):
    path = write(tmp_path, "crash.log", PY_TRACE)
    assert cli.main([str(path), "--json"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["kind"] == "ValueError"
    assert report["location"]["line"] == 12
    assert report["frames"][0]["yours"] is True


def test_frames_are_capped_unless_all_is_given(tmp_path, capsys):
    body = "".join('  File "/srv/app/x.py", line {0}, in f{0}\n'.format(n)
                   for n in range(1, 10))
    text = "Traceback (most recent call last):\n" + body + "ValueError: bad\n"
    path = write(tmp_path, "deep.log", text)
    assert cli.main([str(path)]) == 0
    out = capsys.readouterr().out
    assert "frames:   9 total" in out
    assert "4 more frame(s)" in out
    assert cli.main([str(path), "--all"]) == 0
    out = capsys.readouterr().out
    assert "more frame(s)" not in out
    assert "f9" in out


def test_stdin_is_read_when_no_file_is_given(monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO(PY_TRACE))
    assert cli.main([]) == 0
    assert "error:    ValueError" in capsys.readouterr().out


def test_dash_means_stdin(monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO(JS_TRACE))
    assert cli.main(["-"]) == 0
    assert "language: javascript" in capsys.readouterr().out


# --- the problems the tool exists to report ---------------------------------

def test_input_without_a_trace_exits_one(tmp_path, capsys):
    path = write(tmp_path, "notes.txt", "just some notes\nno error here\n")
    assert cli.main([str(path)]) == 1
    assert "no Python, JavaScript or Java stack trace" in capsys.readouterr().err


def test_empty_input_exits_one(tmp_path, capsys):
    path = write(tmp_path, "empty.log", "")
    assert cli.main([str(path)]) == 1


def test_missing_file_exits_two(tmp_path, capsys):
    assert cli.main([str(tmp_path / "nope.log")]) == 2
    assert "aierror:" in capsys.readouterr().err


def test_unknown_exception_gets_the_fallback_note():
    text = ("Traceback (most recent call last):\n"
            '  File "/srv/app/x.py", line 3, in go\n'
            "    raise MyCustomError('nope')\n"
            "MyCustomError: nope\n")
    report = cli.parse(text)
    assert report["kind_short"] == "MyCustomError"
    assert cli.explanation_for(report) is cli.FALLBACK
    assert "read the message above" in cli.render(report)


def test_noise_around_the_traceback_is_ignored():
    text = ("2027-01-01 INFO starting\n" + PY_TRACE + "2027-01-01 INFO done\n")
    report = cli.parse(text)
    assert report["kind"] == "ValueError"
    assert report["frame_count"] == 3


# --- input validation and bounds -------------------------------------------

def test_read_input_is_bounded(tmp_path):
    path = write(tmp_path, "big.log", "x" * 5000)
    text, truncated = cli.read_input(str(path), max_bytes=100)
    assert len(text) == 100
    assert truncated is True


def test_read_input_reports_no_truncation_for_small_input(tmp_path):
    path = write(tmp_path, "small.log", PY_TRACE)
    text, truncated = cli.read_input(str(path))
    assert text == PY_TRACE
    assert truncated is False


def test_the_whole_traceback_survives_a_small_cap(tmp_path):
    path = write(tmp_path, "crash.log", PY_TRACE + "x" * 5000)
    text, truncated = cli.read_input(str(path), max_bytes=2000)
    assert truncated is True
    assert "Traceback (most recent call last):" in text
    assert cli.parse(text)["kind"] == "ValueError"


def test_is_user_code_knowledge():
    assert cli.is_user_code("/srv/app/main.py", "python") is True
    assert cli.is_user_code("/usr/lib/python3.12/site-packages/x.py", "python") is False
    assert cli.is_user_code("/srv/web/src/a.js", "javascript") is True
    assert cli.is_user_code("/srv/web/node_modules/a/index.js", "javascript") is False
    assert cli.is_user_code("node:internal/process", "javascript") is False
    assert cli.is_user_code("App.java", "java", "com.example.App.run") is True
    assert cli.is_user_code("ArrayList.java", "java", "java.util.ArrayList.forEach") is False


def test_kind_and_message_are_length_capped():
    text = ("Traceback (most recent call last):\n"
            '  File "/srv/app/x.py", line 1, in go\n'
            "ValueError: " + "m" * 5000 + "\n")
    report = cli.parse(text)
    assert len(report["message"]) == cli.MAX_MESSAGE


def test_version_flag(capsys):
    with pytest.raises(SystemExit) as exc:
        cli.main(["--version"])
    assert exc.value.code == 0
    assert "aierror " + cli.VERSION in capsys.readouterr().out


# --- static safety checks ---------------------------------------------------

def test_source_has_no_shell_or_eval():
    source = pathlib.Path(cli.__file__).read_text(encoding="utf-8")
    for banned in ("eval(", "exec(", "shell=True", "subprocess", "os.system", "os.popen"):
        assert banned not in source


def test_source_has_no_network_or_write_calls():
    source = pathlib.Path(cli.__file__).read_text(encoding="utf-8")
    for banned in ("urllib", "socket", "http.client", "requests", "open(", "\"w\""):
        assert banned not in source.replace('open(path, "rb")', "")
