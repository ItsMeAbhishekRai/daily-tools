import dupfind_main as cli


def _write(folder, name, content):
    path = folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    return path


def test_finds_a_duplicate_pair(tmp_path):
    _write(tmp_path, "a.txt", "same content")
    _write(tmp_path, "nested/b.txt", "same content")
    _write(tmp_path, "c.txt", "different")
    groups = cli.find(str(tmp_path))
    assert len(groups) == 1
    assert len(groups[0]["paths"]) == 2


def test_ignores_files_of_the_same_size_with_different_content(tmp_path):
    _write(tmp_path, "a.txt", "abc")
    _write(tmp_path, "b.txt", "xyz")
    assert cli.find(str(tmp_path)) == []


def test_ignores_unique_files(tmp_path):
    _write(tmp_path, "only.txt", "alone")
    assert cli.find(str(tmp_path)) == []


def test_min_size_filter(tmp_path):
    _write(tmp_path, "a.txt", "x")
    _write(tmp_path, "b.txt", "x")
    assert cli.find(str(tmp_path), min_size=10) == []


def test_wasted_bytes_is_computed():
    groups = [{"size": 100, "paths": ["a", "b", "c"]}]
    assert cli.wasted_bytes(groups) == 200


def test_groups_are_sorted_by_waste(tmp_path):
    _write(tmp_path, "big1.bin", "x" * 1000)
    _write(tmp_path, "big2.bin", "x" * 1000)
    _write(tmp_path, "small1.txt", "yy")
    _write(tmp_path, "small2.txt", "yy")
    groups = cli.find(str(tmp_path))
    assert groups[0]["size"] == 1000


def test_human_readable_sizes():
    assert cli.human(512).endswith("B")
    assert cli.human(2048) == "2.0 KB"


def test_render_lists_the_files(tmp_path):
    _write(tmp_path, "a.txt", "same")
    _write(tmp_path, "b.txt", "same")
    text = cli.render(cli.find(str(tmp_path)), str(tmp_path))
    assert "a.txt" in text and "b.txt" in text
    assert "wasted" in text


def test_render_says_nothing_when_clean(tmp_path):
    _write(tmp_path, "a.txt", "one")
    assert "no duplicates" in cli.render(cli.find(str(tmp_path)), str(tmp_path))


def test_main_exit_codes(tmp_path, capsys):
    _write(tmp_path, "a.txt", "same")
    _write(tmp_path, "b.txt", "same")
    assert cli.main([str(tmp_path)]) == 1
    clean = tmp_path / "clean"
    _write(clean, "a.txt", "only")
    assert cli.main([str(clean)]) == 0


def test_main_rejects_a_file(capsys, tmp_path):
    target = _write(tmp_path, "a.txt", "x")
    assert cli.main([str(target)]) == 2


# --- regression test for DT-20261215-044 ------------------------------------

def test_walk_errors_are_collected(tmp_path):
    locked = tmp_path / "locked"
    locked.mkdir()
    (locked / "f.bin").write_bytes(b"x" * 10)
    locked.chmod(0o000)
    try:
        errors = []
        list(cli.walk_files(str(tmp_path), 1, errors))
        assert errors, "an unreadable folder must be reported"
    finally:
        locked.chmod(0o755)
