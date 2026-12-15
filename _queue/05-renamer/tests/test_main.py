import json

import renamer_main as cli


def _touch(folder, *names):
    for name in names:
        (folder / name).write_text(name)


def test_new_name_fields():
    assert cli.new_name("photo_{n:03d}", 2, "a", ".jpg") == "photo_002"
    assert cli.new_name("{stem}-x{ext}", 1, "a", ".jpg") == "a-x.jpg"
    assert cli.new_name("{name}.bak", 1, "a", ".jpg") == "a.jpg.bak"


def test_new_name_rejects_bad_pattern():
    try:
        cli.new_name("{nope}", 1, "a", ".jpg")
    except ValueError as exc:
        assert "bad pattern" in str(exc)
    else:
        raise AssertionError("expected ValueError")


def test_plan_sorts_and_numbers(tmp_path):
    _touch(tmp_path, "b.jpg", "a.jpg", "c.jpg")
    pairs = cli.plan(str(tmp_path), "img_{n:02d}.jpg")
    assert pairs[0] == ("a.jpg", "img_01.jpg")
    assert pairs[2] == ("c.jpg", "img_03.jpg")


def test_pattern_without_ext_keeps_the_original_extension(tmp_path):
    _touch(tmp_path, "a.tar.gz")
    assert cli.plan(str(tmp_path), "backup_{n}") == [("a.tar.gz", "backup_1.gz")]


def test_plan_can_start_higher(tmp_path):
    _touch(tmp_path, "a.jpg")
    assert cli.plan(str(tmp_path), "x{n}", start=7) == [("a.jpg", "x7.jpg")]


def test_plan_filters_by_extension(tmp_path):
    _touch(tmp_path, "a.jpg", "b.txt")
    pairs = cli.plan(str(tmp_path), "img_{n}", only_ext="jpg")
    assert pairs == [("a.jpg", "img_1.jpg")]


def test_plan_accepts_extension_without_dot(tmp_path):
    _touch(tmp_path, "a.JPG")
    assert cli.plan(str(tmp_path), "p{n}", only_ext="jpg") == [("a.JPG", "p1.JPG")]


def test_plan_skips_folders(tmp_path):
    (tmp_path / "sub").mkdir()
    _touch(tmp_path, "a.jpg")
    assert [old for old, _new in cli.plan(str(tmp_path), "p{n}")] == ["a.jpg"]


def test_plan_with_no_matches(tmp_path):
    assert cli.plan(str(tmp_path), "p{n}") == []


def test_problems_finds_an_existing_target(tmp_path):
    _touch(tmp_path, "a.jpg", "keep.jpg")
    pairs = [("a.jpg", "keep.jpg")]
    issues = cli.problems(str(tmp_path), pairs)
    assert issues and "already exists" in issues[0]


def test_problems_allows_renaming_over_a_file_being_moved(tmp_path):
    _touch(tmp_path, "a.jpg", "b.jpg")
    pairs = [("a.jpg", "b.jpg"), ("b.jpg", "c.jpg")]
    assert cli.problems(str(tmp_path), pairs) == []


def test_problems_detects_duplicate_targets():
    assert cli.problems("/tmp", [("a", "same"), ("b", "same")])


def test_apply_renames_and_swaps_safely(tmp_path):
    _touch(tmp_path, "a.txt", "b.txt")
    pairs = [("a.txt", "b.txt"), ("b.txt", "a.txt")]
    cli.apply(str(tmp_path), pairs)
    assert (tmp_path / "a.txt").read_text() == "b.txt"
    assert (tmp_path / "b.txt").read_text() == "a.txt"


def test_dry_run_changes_nothing(tmp_path, capsys):
    _touch(tmp_path, "a.jpg")
    assert cli.main([str(tmp_path), "-p", "p{n}"]) == 0
    assert "dry run" in capsys.readouterr().out
    assert (tmp_path / "a.jpg").exists()


def test_apply_renames_and_writes_undo(tmp_path, capsys):
    _touch(tmp_path, "a.jpg")
    undo = tmp_path / "undo.json"
    assert cli.main([str(tmp_path), "-p", "p{n}", "--apply", "--undo-file", str(undo)]) == 0
    assert (tmp_path / "p1.jpg").exists()
    data = json.loads(undo.read_text())
    assert data["renames"] == [{"from": "p1.jpg", "to": "a.jpg"}]


def test_apply_refuses_when_two_files_would_collide(tmp_path, capsys):
    _touch(tmp_path, "a.jpg", "b.jpg")
    assert cli.main([str(tmp_path), "-p", "same{ext}", "--apply"]) == 1
    assert (tmp_path / "a.jpg").exists()
    assert (tmp_path / "b.jpg").exists()


def test_apply_allows_a_chain_of_renames(tmp_path):
    _touch(tmp_path, "a.jpg", "p1.jpg")
    assert cli.main([str(tmp_path), "-p", "p{n}", "--apply"]) == 0
    assert (tmp_path / "p1.jpg").read_text() == "a.jpg"
    assert (tmp_path / "p2.jpg").read_text() == "p1.jpg"


def test_missing_folder_is_an_error(tmp_path):
    assert cli.main([str(tmp_path / "nope"), "-p", "p{n}"]) == 2
