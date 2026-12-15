import os

import dirstat_main as cli


def test_human():
    assert cli.human(0) == "0B"
    assert cli.human(999) == "999B"
    assert cli.human(1024) == "1.0K"
    assert cli.human(1536) == "1.5K"
    assert cli.human(1024 ** 3) == "1.0G"


def test_dir_size_counts_nested_files(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "one.txt").write_bytes(b"x" * 100)
    (tmp_path / "two.txt").write_bytes(b"y" * 50)
    assert cli.dir_size(str(tmp_path)) == 150


def test_entry_size_file_and_folder(tmp_path):
    (tmp_path / "f.txt").write_bytes(b"z" * 10)
    (tmp_path / "d").mkdir()
    (tmp_path / "d" / "in.txt").write_bytes(b"z" * 30)
    assert cli.entry_size(str(tmp_path / "f.txt")) == 10
    assert cli.entry_size(str(tmp_path / "d")) == 30


def test_top_entries_sorted_and_limited(tmp_path):
    (tmp_path / "small.txt").write_bytes(b"s" * 10)
    (tmp_path / "big.txt").write_bytes(b"b" * 900)
    (tmp_path / "medium.txt").write_bytes(b"m" * 100)
    result = cli.top_entries(str(tmp_path), limit=2)
    assert [name for name, _size, _isdir in result] == ["big.txt", "medium.txt"]
    assert result[0][1] == 900


def test_top_entries_missing_folder():
    assert cli.top_entries("/definitely/not/here") == []


def test_bar_is_fixed_width():
    assert len(cli.bar(50, 100, width=10)) == 10
    assert cli.bar(100, 100, width=10) == "#" * 10
    assert cli.bar(0, 100, width=10) == "-" * 10


def test_render_lists_entries(tmp_path):
    (tmp_path / "keep.txt").write_bytes(b"k" * 20)
    text = cli.render(str(tmp_path))
    assert "keep.txt" in text
    assert "dirstat" in text


def test_main_rejects_a_file(tmp_path):
    target = tmp_path / "file.txt"
    target.write_text("hi")
    assert cli.main([str(target)]) == 2


def test_main_on_a_folder(tmp_path, capsys):
    (tmp_path / "x.txt").write_bytes(b"x" * 5)
    assert cli.main([str(tmp_path)]) == 0
    assert "x.txt" in capsys.readouterr().out
