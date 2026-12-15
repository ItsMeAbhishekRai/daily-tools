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


# --- regression tests for DT-20261215-031, -032, -033, -034 -----------------

def _files(folder, names):
    folder.mkdir(parents=True, exist_ok=True)
    for name in names:
        (folder / name).write_text("x")


def test_pattern_cannot_escape_the_folder(tmp_path):
    """'../moved_{n}' used to move files out of the named folder."""
    folder = tmp_path / "sub"
    _files(folder, ["a.txt", "b.txt"])
    assert cli.main([str(folder), "-p", "../moved_{n}", "--apply"]) == 2
    assert sorted(p.name for p in folder.iterdir()) == ["a.txt", "b.txt"]
    assert not (tmp_path / "moved_1.txt").exists()


def test_absolute_pattern_is_refused(tmp_path):
    folder = tmp_path / "sub"
    _files(folder, ["a.txt"])
    assert cli.main([str(folder), "-p", "/tmp/elsewhere_{n}", "--apply"]) == 2
    assert (folder / "a.txt").exists()


def test_oversized_name_is_refused(tmp_path):
    """'{n:>50000000}' produced 150 MB of plan text."""
    folder = tmp_path / "sub"
    _files(folder, ["a.txt"])
    assert cli.main([str(folder), "-p", "{n:>50000000}"]) == 2


def test_failed_rename_restores_every_name(tmp_path):
    """A directory named .renamer-b.txt used to abort mid-way with a traceback."""
    folder = tmp_path / "sub"
    _files(folder, ["a.txt", "b.txt"])
    (folder / ".renamer-b.txt").mkdir()
    rc = cli.main([str(folder), "-p", "x{n}", "--apply"])
    assert rc == 1
    assert (folder / "a.txt").exists(), "a.txt must be back at its original name"
    assert (folder / "b.txt").exists()
    assert not (folder / "x1.txt").exists()


def test_undo_reverses_a_manifest(tmp_path):
    folder = tmp_path / "sub"
    _files(folder, ["a.txt", "b.txt"])
    manifest = tmp_path / "undo.json"
    assert cli.main([str(folder), "-p", "renamed_{n}", "--apply",
                     "--undo-file", str(manifest)]) == 0
    assert sorted(p.name for p in folder.iterdir()) == ["renamed_1.txt", "renamed_2.txt"]
    assert cli.main(["--undo", str(manifest)]) == 0
    assert sorted(p.name for p in folder.iterdir()) == ["a.txt", "b.txt"]
