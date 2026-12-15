import json

import pytest

import jsonfmt_main as cli


def test_parse_returns_the_data():
    assert cli.parse('{"a": 1}') == {"a": 1}


def test_parse_reports_line_and_column():
    with pytest.raises(ValueError) as caught:
        cli.parse('{\n  "a": [1,],\n}')
    message = str(caught.value)
    assert "line 2" in message
    assert "^" in message


def test_parse_shows_the_offending_line():
    with pytest.raises(ValueError) as caught:
        cli.parse('{"a": 1, "b": ,}')
    assert '{"a": 1, "b": ,}' in str(caught.value)


def test_format_is_stable_and_indented():
    text = cli.format_json({"a": 1, "b": [2, 3]})
    assert text.splitlines()[0] == "{"
    assert "  \"a\": 1" in text
    assert json.loads(text) == {"a": 1, "b": [2, 3]}


def test_minify_is_one_line():
    text = cli.format_json({"a": 1, "b": 2}, minify=True)
    assert text == '{"a":1,"b":2}'


def test_sort_keys():
    text = cli.format_json({"b": 1, "a": 2}, sort_keys=True, minify=True)
    assert text == '{"a":2,"b":1}'


def test_arrays_are_never_reordered():
    assert cli.parse("[3, 1, 2]") == [3, 1, 2]
    assert cli.format_json([3, 1, 2], minify=True) == "[3,1,2]"


def test_main_pretty_prints_a_file(tmp_path, capsys):
    target = tmp_path / "data.json"
    target.write_text('{"a":1,"b":[2,3]}')
    assert cli.main([str(target)]) == 0
    assert '"a": 1' in capsys.readouterr().out


def test_main_reports_a_broken_file(tmp_path, capsys):
    target = tmp_path / "broken.json"
    target.write_text('{\n  "a": [1,],\n}')
    assert cli.main([str(target)]) == 1
    assert "line 2" in capsys.readouterr().err


def test_main_validate_says_nothing_on_stdout(tmp_path, capsys):
    target = tmp_path / "ok.json"
    target.write_text('{"a": 1}')
    assert cli.main([str(target), "--validate"]) == 0
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "valid" in captured.err


def test_main_minify(tmp_path, capsys):
    target = tmp_path / "data.json"
    target.write_text('{"a": 1, "b": 2}')
    assert cli.main([str(target), "--minify"]) == 0
    assert capsys.readouterr().out.strip() == '{"a":1,"b":2}'


# --- regression test for DT-20261215-041 ------------------------------------

def test_huge_indent_is_rejected(tmp_path, capsys):
    """--indent 200000 produced 800 KB of output from an 11-byte document."""
    target = tmp_path / "a.json"
    target.write_text('{"a":{"b":1}}')
    assert cli.main([str(target), "-i", "200000"]) == 2
    assert "16 or less" in capsys.readouterr().err
