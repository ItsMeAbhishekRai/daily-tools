import json
import os

import pytest

import organizer_main as org


def touch(path, text=""):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def run(capsys, *args):
    code = org.main(list(args))
    out, err = capsys.readouterr()
    return code, out, err


# --- classification ---------------------------------------------------------

def test_folder_for_categories():
    assert org.folder_for("photo.JPG") == "Images"
    assert org.folder_for("report.pdf") == "Documents"
    assert org.folder_for("song.mp3") == "Audio"
    assert org.folder_for("clip.mp4") == "Video"
    assert org.folder_for("archive.tar.gz") == "Archives"
    assert org.folder_for("script.py") == "Code"
    assert org.folder_for("setup.exe") == "Installers"
    assert org.folder_for("font.woff2") == "Fonts"
    assert org.folder_for("mystery.xyz") == "Other"
    assert org.folder_for("README") == "Other"


def test_folder_for_ext_mode():
    assert org.folder_for("photo.JPG", "ext") == "jpg"
    assert org.folder_for("README", "ext") == "other"
    assert org.folder_for("bad.a$b", "ext") == "other"


def test_invalid_by_raises():
    with pytest.raises(ValueError):
        org.folder_for("a.txt", "size")


def test_extension_of_rejects_long_and_unsafe_extensions():
    assert org.extension_of("a.TXT") == "txt"
    assert org.extension_of("a." + "x" * 20) == ""
    assert org.extension_of("a.a$b") == ""
    assert org.extension_of("noext") == ""


# --- dry run and apply ------------------------------------------------------

def test_dry_run_is_default_and_changes_nothing(tmp_path, capsys):
    touch(tmp_path / "photo.jpg", "x")
    touch(tmp_path / "notes.txt", "y")
    code, out, err = run(capsys, str(tmp_path))
    assert code == 0
    assert "dry run" in out
    assert "Images/photo.jpg" in out
    assert "Documents/notes.txt" in out
    assert (tmp_path / "photo.jpg").exists()
    assert (tmp_path / "notes.txt").exists()
    assert not (tmp_path / "Images").exists()
    assert err == ""


def test_apply_moves_and_preserves_content(tmp_path, capsys):
    touch(tmp_path / "photo.jpg", "image-bytes")
    touch(tmp_path / "notes.txt", "text-bytes")
    code, out, err = run(capsys, str(tmp_path), "--apply")
    assert code == 0
    assert (tmp_path / "Images" / "photo.jpg").read_text(encoding="utf-8") == "image-bytes"
    assert (tmp_path / "Documents" / "notes.txt").read_text(encoding="utf-8") == "text-bytes"
    assert not (tmp_path / "photo.jpg").exists()
    assert not (tmp_path / "notes.txt").exists()
    assert "moved photo.jpg -> Images/photo.jpg" in out
    assert err == ""


def test_by_ext_apply(tmp_path, capsys):
    touch(tmp_path / "a.txt", "a")
    touch(tmp_path / "b.txt", "b")
    touch(tmp_path / "c.md", "c")
    code, out, err = run(capsys, str(tmp_path), "--by", "ext", "--apply")
    assert code == 0
    assert (tmp_path / "txt" / "a.txt").exists()
    assert (tmp_path / "txt" / "b.txt").exists()
    assert (tmp_path / "md" / "c.md").exists()
    assert err == ""


def test_uppercase_extension_is_normalised_in_ext_mode(tmp_path, capsys):
    touch(tmp_path / "PHOTO.JPG", "x")
    code, out, err = run(capsys, str(tmp_path), "--by", "ext", "--apply")
    assert code == 0
    assert (tmp_path / "jpg" / "PHOTO.JPG").exists()


def test_unknown_extension_goes_to_other(tmp_path, capsys):
    touch(tmp_path / "data.xyz", "x")
    touch(tmp_path / "weird.a$b", "y")
    code, out, err = run(capsys, str(tmp_path), "--apply")
    assert code == 0
    assert (tmp_path / "Other" / "data.xyz").exists()
    assert (tmp_path / "Other" / "weird.a$b").exists()


def test_no_extension_goes_to_other(tmp_path, capsys):
    touch(tmp_path / "README", "x")
    code, out, err = run(capsys, str(tmp_path), "--apply")
    assert code == 0
    assert (tmp_path / "Other" / "README").exists()


def test_only_needed_folders_are_created(tmp_path, capsys):
    touch(tmp_path / "notes.txt", "x")
    code, out, err = run(capsys, str(tmp_path), "--apply")
    assert code == 0
    assert (tmp_path / "Documents").is_dir()
    assert not (tmp_path / "Images").exists()


# --- collisions -------------------------------------------------------------

def test_collision_gets_numbered_suffix_without_overwrite(tmp_path, capsys):
    touch(tmp_path / "Images" / "photo.jpg", "old")
    touch(tmp_path / "photo.jpg", "new")
    code, out, err = run(capsys, str(tmp_path), "--apply")
    assert code == 0
    assert (tmp_path / "Images" / "photo.jpg").read_text(encoding="utf-8") == "old"
    assert (tmp_path / "Images" / "photo (1).jpg").read_text(encoding="utf-8") == "new"
    assert not (tmp_path / "photo.jpg").exists()


def test_collision_is_shown_in_dry_run(tmp_path, capsys):
    touch(tmp_path / "Images" / "photo.jpg", "old")
    touch(tmp_path / "photo.jpg", "new")
    code, out, err = run(capsys, str(tmp_path))
    assert code == 0
    assert "Images/photo (1).jpg" in out
    assert (tmp_path / "photo.jpg").exists()


def test_second_apply_is_a_noop(tmp_path, capsys):
    touch(tmp_path / "photo.jpg", "x")
    code, out, err = run(capsys, str(tmp_path), "--apply")
    assert code == 0
    code, out, err = run(capsys, str(tmp_path), "--apply")
    assert code == 0
    assert "no files to organize" in out
    assert (tmp_path / "Images" / "photo.jpg").read_text(encoding="utf-8") == "x"


# --- hidden, symlinks, special files ---------------------------------------

def test_hidden_files_skipped_by_default(tmp_path, capsys):
    touch(tmp_path / ".secret.txt", "s")
    touch(tmp_path / "visible.txt", "v")
    code, out, err = run(capsys, str(tmp_path), "--apply")
    assert code == 0
    assert (tmp_path / ".secret.txt").exists()
    assert (tmp_path / "Documents" / "visible.txt").exists()
    assert "skipped 1 hidden" in out


def test_hidden_files_included_with_flag(tmp_path, capsys):
    touch(tmp_path / ".secret.txt", "s")
    code, out, err = run(capsys, str(tmp_path), "--include-hidden", "--apply")
    assert code == 0
    assert (tmp_path / "Documents" / ".secret.txt").exists()


def test_symlinks_and_directories_are_skipped(tmp_path, capsys):
    outside = tmp_path.parent / (tmp_path.name + "-outside.txt")
    outside.write_text("outside", encoding="utf-8")
    os.symlink(str(outside), str(tmp_path / "link.txt"))
    (tmp_path / "subdir").mkdir()
    touch(tmp_path / "photo.jpg", "x")
    code, out, err = run(capsys, str(tmp_path), "--apply")
    assert code == 0
    assert os.path.islink(str(tmp_path / "link.txt"))
    assert (tmp_path / "subdir").is_dir()
    assert (tmp_path / "Images" / "photo.jpg").exists()
    assert "0 hidden, 2 special" in out


def test_symlinked_root_is_refused(tmp_path, capsys):
    real = tmp_path / "real"
    real.mkdir()
    touch(real / "photo.jpg", "x")
    link = tmp_path / "link"
    os.symlink(str(real), str(link))
    code, out, err = run(capsys, str(link))
    assert code == 2
    assert "symlink" in err
    assert (real / "photo.jpg").exists()


def test_symlinked_destination_folder_is_refused(tmp_path, capsys):
    outside = tmp_path.parent / (tmp_path.name + "-dest")
    outside.mkdir()
    touch(tmp_path / "photo.jpg", "x")
    os.symlink(str(outside), str(tmp_path / "Images"))
    code, out, err = run(capsys, str(tmp_path), "--apply")
    assert code == 2
    assert "symlink" in err
    assert (tmp_path / "photo.jpg").exists()
    assert list(outside.iterdir()) == []


def test_destination_folder_that_is_a_file_is_refused(tmp_path, capsys):
    touch(tmp_path / "Images", "not a folder")
    touch(tmp_path / "photo.jpg", "x")
    code, out, err = run(capsys, str(tmp_path), "--apply")
    assert code == 2
    assert "not a folder" in err
    assert (tmp_path / "photo.jpg").exists()


# --- JSON output ------------------------------------------------------------

def test_json_dry_run(tmp_path, capsys):
    touch(tmp_path / "photo.jpg", "x")
    touch(tmp_path / ".hidden", "h")
    code, out, err = run(capsys, str(tmp_path), "--json")
    assert code == 0
    data = json.loads(out)
    assert data["dry_run"] is True
    assert data["by"] == "category"
    assert data["count"] == 1
    assert data["moved"] == 0
    assert data["moves"] == [{"from": "photo.jpg", "to": "Images/photo.jpg"}]
    assert data["folders"] == ["Images"]
    assert data["skipped"] == {"hidden": 1, "special": 0}
    assert data["failed"] == []


def test_json_apply(tmp_path, capsys):
    touch(tmp_path / "photo.jpg", "x")
    touch(tmp_path / "notes.txt", "y")
    code, out, err = run(capsys, str(tmp_path), "--apply", "--json")
    assert code == 0
    data = json.loads(out)
    assert data["dry_run"] is False
    assert data["moved"] == 2
    assert data["count"] == 2
    assert data["failed"] == []
    assert sorted(data["folders"]) == ["Documents", "Images"]
    assert (tmp_path / "Images" / "photo.jpg").exists()
    assert (tmp_path / "Documents" / "notes.txt").exists()


# --- input validation and bounds -------------------------------------------

def test_missing_folder_exit_2(tmp_path, capsys):
    code, out, err = run(capsys, str(tmp_path / "nope"))
    assert code == 2
    assert "does not exist" in err


def test_file_as_folder_exit_2(tmp_path, capsys):
    target = touch(tmp_path / "file.txt", "x")
    code, out, err = run(capsys, str(target))
    assert code == 2
    assert "not a folder" in err


def test_invalid_by_choice_exits_2(tmp_path):
    with pytest.raises(SystemExit) as exc:
        org.main([str(tmp_path), "--by", "size"])
    assert exc.value.code == 2


def test_empty_folder(tmp_path, capsys):
    code, out, err = run(capsys, str(tmp_path))
    assert code == 0
    assert "no files to organize" in out


def test_hidden_only_folder(tmp_path, capsys):
    touch(tmp_path / ".secret", "s")
    code, out, err = run(capsys, str(tmp_path))
    assert code == 0
    assert "no files to organize" in out
    assert "skipped 1 hidden" in out


def test_output_is_sorted(tmp_path, capsys):
    touch(tmp_path / "z.txt", "z")
    touch(tmp_path / "a.txt", "a")
    code, out, err = run(capsys, str(tmp_path))
    assert code == 0
    assert out.index("a.txt") < out.index("z.txt")


def test_spaces_and_unicode_names(tmp_path, capsys):
    touch(tmp_path / "my photo 1.jpg", "x")
    touch(tmp_path / "नमस्ते.txt", "y")
    code, out, err = run(capsys, str(tmp_path), "--apply")
    assert code == 0
    assert (tmp_path / "Images" / "my photo 1.jpg").exists()
    assert (tmp_path / "Documents" / "नमस्ते.txt").exists()


def test_entry_limit_is_enforced(tmp_path, capsys, monkeypatch):
    for index in range(4):
        touch(tmp_path / "f{0}.txt".format(index), "x")
    monkeypatch.setattr(org, "MAX_ENTRIES", 3)
    code, out, err = run(capsys, str(tmp_path))
    assert code == 2
    assert "more than 3 entries" in err


def test_plan_returns_relative_paths(tmp_path):
    touch(tmp_path / "photo.jpg", "x")
    moves, skipped = org.plan_moves(str(tmp_path))
    assert moves[0]["to"] == "Images/photo.jpg"
    assert not os.path.isabs(moves[0]["to"])
    assert skipped == {"hidden": 0, "special": 0}


def test_missing_source_is_reported_as_failure(tmp_path):
    target = touch(tmp_path / "photo.jpg", "x")
    moves, skipped = org.plan_moves(str(tmp_path))
    target.unlink()
    moved, failed = org.apply_moves(str(tmp_path), moves)
    assert moved == 0
    assert len(failed) == 1
    assert failed[0]["from"] == "photo.jpg"


def test_long_filename_is_trimmed_for_destination():
    long_name = "a" * 300 + ".txt"
    fitted = org.fit_destination_name(long_name)
    assert len(fitted) <= org.MAX_NAME_CHARS
    assert fitted.endswith(".txt")
    numbered = org.numbered_name(fitted, 12)
    assert len(numbered) <= org.MAX_NAME_CHARS
    assert numbered.endswith(" (12).txt")
