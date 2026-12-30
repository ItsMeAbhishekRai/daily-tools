import json
import os
import pathlib
import zipfile

import pytest

import folderbackup_main as cli


def tree(root: pathlib.Path) -> pathlib.Path:
    """A small folder with a subfolder, two files and a hidden file."""
    (root / "docs").mkdir(parents=True)
    (root / "todo.txt").write_text("one\n")
    (root / "docs" / "plan.md").write_text("plan\n")
    (root / ".hidden").write_text("x")
    return root


def test_collect_lists_files_sorted_with_posix_names(tmp_path):
    entries, skipped = cli.collect(tree(tmp_path / "notes"))
    assert [entry.arcname for entry in entries] == [".hidden", "docs/plan.md", "todo.txt"]
    assert skipped == []
    assert sum(entry.size for entry in entries) == 4 + 5 + 1


def test_collect_skips_an_excluded_folder(tmp_path):
    root = tree(tmp_path / "notes")
    entries, skipped = cli.collect(root, patterns=["docs", "*.md"])
    assert [entry.arcname for entry in entries] == [".hidden", "todo.txt"]
    assert ("docs", "excluded") in skipped


def test_collect_skips_a_file_over_the_size_limit(tmp_path):
    root = tmp_path / "notes"
    root.mkdir()
    (root / "big.bin").write_bytes(b"x" * 2048)
    (root / "small.bin").write_bytes(b"x" * 8)
    entries, skipped = cli.collect(root, max_file_size=1024)
    assert [entry.arcname for entry in entries] == ["small.bin"]
    assert skipped == [("big.bin", "over the size limit")]


def test_collect_refuses_more_files_than_the_limit(tmp_path):
    root = tmp_path / "notes"
    root.mkdir()
    for index in range(3):
        (root / "f{0}.txt".format(index)).write_text("x")
    with pytest.raises(cli.BackupError):
        cli.collect(root, max_files=2)


def test_collect_refuses_something_that_is_not_a_folder(tmp_path):
    target = tmp_path / "file.txt"
    target.write_text("x")
    with pytest.raises(cli.BackupError):
        cli.collect(target)


def test_a_symlinked_folder_is_never_descended_into(tmp_path):
    root = tree(tmp_path / "notes")
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "secret.txt").write_text("secret")
    try:
        os.symlink(outside, root / "link")
    except (OSError, NotImplementedError):
        pytest.skip("symlinks are not available here")
    entries, skipped = cli.collect(root, follow_symlinks=True)
    names = [entry.arcname for entry in entries]
    assert "secret.txt" not in names
    assert ("link", "symlink to a folder") in skipped


def test_a_file_symlink_is_skipped_by_default(tmp_path):
    root = tmp_path / "notes"
    root.mkdir()
    (root / "real.txt").write_text("real")
    try:
        os.symlink(root / "real.txt", root / "alias.txt")
    except (OSError, NotImplementedError):
        pytest.skip("symlinks are not available here")
    entries, skipped = cli.collect(root)
    assert [entry.arcname for entry in entries] == ["real.txt"]
    assert ("alias.txt", "symlink") in skipped


def test_a_file_symlink_inside_the_folder_is_followed_when_asked(tmp_path):
    root = tmp_path / "notes"
    root.mkdir()
    (root / "real.txt").write_text("real")
    try:
        os.symlink(root / "real.txt", root / "alias.txt")
    except (OSError, NotImplementedError):
        pytest.skip("symlinks are not available here")
    entries, _ = cli.collect(root, follow_symlinks=True)
    assert [entry.arcname for entry in entries] == ["alias.txt", "real.txt"]


def test_a_file_symlink_pointing_outside_is_never_followed(tmp_path):
    root = tmp_path / "notes"
    root.mkdir()
    secret = tmp_path / "secret.txt"
    secret.write_text("secret")
    try:
        os.symlink(secret, root / "leak.txt")
    except (OSError, NotImplementedError):
        pytest.skip("symlinks are not available here")
    entries, skipped = cli.collect(root, follow_symlinks=True)
    assert entries == []
    assert skipped == [("leak.txt", "symlink pointing outside the folder")]


def test_archive_name_is_the_folder_name_plus_a_timestamp(tmp_path):
    from datetime import datetime

    root = tmp_path / "my notes"
    root.mkdir()
    name = cli.archive_name(str(root), now=datetime(2026, 12, 21, 9, 30, 5))
    assert name == "my-notes-20261221-093005.zip"


def test_archive_name_uses_the_name_given(tmp_path):
    assert cli.archive_name("notes", name="snapshot") == "snapshot.zip"
    assert cli.archive_name("notes", name="snapshot.zip") == "snapshot.zip"


def test_archive_name_refuses_a_path(tmp_path):
    with pytest.raises(cli.BackupError):
        cli.archive_name("notes", name="../../etc/passwd")


def test_sanitise_keeps_letters_digits_and_dots():
    assert cli.sanitise("a b/c") == "a-b-c"
    assert cli.sanitise("...") == "backup"


def test_member_is_safe_flags_escape_attempts():
    assert cli.member_is_safe("docs/plan.md")
    assert cli.member_is_safe("a\\b.txt") is True
    assert cli.member_is_safe("a\\..\\b.txt") is False
    assert cli.member_is_safe("../evil.txt") is False
    assert cli.member_is_safe("docs/../../evil.txt") is False
    assert cli.member_is_safe("/etc/passwd") is False
    assert cli.member_is_safe("C:/windows/system32") is False
    assert cli.member_is_safe("") is False


def test_human_bytes_stays_short():
    assert cli.human_bytes(0) == "0 B"
    assert cli.human_bytes(999) == "999 B"
    assert cli.human_bytes(4096) == "4.0 KB"
    assert cli.human_bytes(5 * 1024 * 1024) == "5.0 MB"


def test_create_writes_the_entries_and_returns_the_sha256(tmp_path):
    root = tree(tmp_path / "notes")
    entries, _ = cli.collect(root)
    target = tmp_path / "notes.zip"
    digest = cli.create(target, entries)
    assert digest == cli.sha256_file(target)
    with zipfile.ZipFile(target) as archive:
        assert sorted(archive.namelist()) == [".hidden", "docs/plan.md", "todo.txt"]
        assert archive.read("todo.txt") == b"one\n"


def test_create_is_reproducible_when_asked(tmp_path):
    root = tree(tmp_path / "notes")
    entries, _ = cli.collect(root)
    first = cli.create(tmp_path / "one.zip", entries, reproducible=True)
    second = cli.create(tmp_path / "two.zip", entries, reproducible=True)
    assert first == second


def test_reproducible_members_carry_a_fixed_timestamp(tmp_path):
    root = tree(tmp_path / "notes")
    entries, _ = cli.collect(root)
    cli.create(tmp_path / "fixed.zip", entries, reproducible=True)
    with zipfile.ZipFile(tmp_path / "fixed.zip") as archive:
        assert archive.infolist()[0].date_time[0] == 1980


def test_inspect_reports_the_entries(tmp_path):
    root = tree(tmp_path / "notes")
    entries, _ = cli.collect(root)
    target = tmp_path / "notes.zip"
    cli.create(target, entries)
    report = cli.inspect(target)
    assert report["files"] == 3
    assert report["bytes"] == 10
    assert report["unsafe"] == []
    assert [entry["name"] for entry in report["entries"]] == [".hidden", "docs/plan.md", "todo.txt"]


def test_inspect_flags_a_member_that_would_escape(tmp_path):
    target = tmp_path / "evil.zip"
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr("../evil.txt", "x")
    report = cli.inspect(target)
    assert report["unsafe"] == ["../evil.txt"]


def test_inspect_refuses_a_file_that_is_not_a_zip(tmp_path):
    target = tmp_path / "not.zip"
    target.write_text("nope")
    with pytest.raises(cli.BackupError):
        cli.inspect(target)


def test_verify_accepts_a_good_archive(tmp_path):
    root = tree(tmp_path / "notes")
    entries, _ = cli.collect(root)
    target = tmp_path / "notes.zip"
    cli.create(target, entries)
    report = cli.verify(target)
    assert report["ok"] is True
    assert report["files"] == 3


def test_verify_catches_a_damaged_member(tmp_path):
    target = tmp_path / "stored.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_STORED) as archive:
        archive.writestr("a.txt", "hello world")
    raw = bytearray(target.read_bytes())
    raw[raw.find(b"hello world")] = ord("H")
    target.write_bytes(bytes(raw))
    report = cli.verify(target)
    assert report["ok"] is False
    assert report["bad"] == "a.txt"


def test_verify_refuses_an_archive_over_its_declared_limit(tmp_path):
    root = tree(tmp_path / "notes")
    entries, _ = cli.collect(root)
    target = tmp_path / "notes.zip"
    cli.create(target, entries)
    with pytest.raises(cli.BackupError):
        cli.verify(target, limit_bytes=1)


def test_main_writes_an_archive_and_reports_it(tmp_path, capsys):
    root = tree(tmp_path / "notes")
    out = tmp_path / "backups"
    code = cli.main([str(root), "--out", str(out), "--name", "notes.zip"])
    assert code == 0
    target = out / "notes.zip"
    assert target.is_file()
    printed = capsys.readouterr().out
    assert "sha256" in printed
    assert "verified  ok" in printed
    assert cli.sha256_file(target) in printed


def test_main_dry_run_writes_nothing(tmp_path, capsys):
    root = tree(tmp_path / "notes")
    out = tmp_path / "backups"
    assert cli.main([str(root), "--out", str(out), "--dry-run"]) == 0
    assert not out.exists()
    printed = capsys.readouterr().out
    assert "dry run" in printed
    assert "docs/plan.md" in printed


def test_main_refuses_to_overwrite_without_force(tmp_path, capsys):
    root = tree(tmp_path / "notes")
    out = tmp_path / "backups"
    assert cli.main([str(root), "--out", str(out), "--name", "notes.zip"]) == 0
    capsys.readouterr()
    assert cli.main([str(root), "--out", str(out), "--name", "notes.zip"]) == 2
    assert "already exists" in capsys.readouterr().err
    assert cli.main([str(root), "--out", str(out), "--name", "notes.zip", "--force"]) == 0


def test_main_json_output_is_parseable(tmp_path, capsys):
    root = tree(tmp_path / "notes")
    out = tmp_path / "backups"
    assert cli.main([str(root), "--out", str(out), "--name", "n.zip", "--json"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["files"] == 3
    assert report["verified"] is True
    assert len(report["sha256"]) == 64


def test_main_refuses_a_traversing_name(tmp_path, capsys):
    root = tree(tmp_path / "notes")
    code = cli.main([str(root), "--out", str(tmp_path / "backups"), "--name", "../escape.zip"])
    assert code == 2
    assert "plain file name" in capsys.readouterr().err
    assert not (tmp_path / "escape.zip").exists()


def test_main_rejects_a_missing_folder(tmp_path, capsys):
    assert cli.main([str(tmp_path / "nope")]) == 2
    assert "does not exist" in capsys.readouterr().err


def test_main_rejects_a_negative_size_limit(tmp_path, capsys):
    root = tree(tmp_path / "notes")
    assert cli.main([str(root), "--max-file-size", "-1"]) == 2
    assert "--max-file-size" in capsys.readouterr().err


def test_main_without_arguments_explains_itself(capsys):
    assert cli.main([]) == 2
    assert "give a folder" in capsys.readouterr().err


def test_main_list_prints_entries(tmp_path, capsys):
    root = tree(tmp_path / "notes")
    out = tmp_path / "backups"
    cli.main([str(root), "--out", str(out), "--name", "notes.zip"])
    capsys.readouterr()
    assert cli.main(["--list", str(out / "notes.zip")]) == 0
    printed = capsys.readouterr().out
    assert "todo.txt" in printed
    assert "SIZE" in printed


def test_main_list_exits_non_zero_for_an_unsafe_archive(tmp_path, capsys):
    target = tmp_path / "evil.zip"
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr("../evil.txt", "x")
    assert cli.main(["--list", str(target)]) == 1
    assert "unsafe member" in capsys.readouterr().err


def test_main_verify_accepts_a_good_archive(tmp_path, capsys):
    root = tree(tmp_path / "notes")
    out = tmp_path / "backups"
    cli.main([str(root), "--out", str(out), "--name", "notes.zip"])
    capsys.readouterr()
    assert cli.main(["--verify", str(out / "notes.zip")]) == 0
    assert "verified" in capsys.readouterr().out


def test_main_verify_fails_on_a_damaged_archive(tmp_path, capsys):
    target = tmp_path / "stored.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_STORED) as archive:
        archive.writestr("a.txt", "hello world")
    raw = bytearray(target.read_bytes())
    raw[raw.find(b"hello world")] = ord("H")
    target.write_bytes(bytes(raw))
    assert cli.main(["--verify", str(target)]) == 1
    assert "damaged" in capsys.readouterr().err


def test_main_reports_the_path_you_asked_for(tmp_path, capsys):
    root = tree(tmp_path / "notes")
    out = tmp_path / "backups"
    assert cli.main([str(root), "--out", str(out), "--name", "notes.zip"]) == 0
    assert "-> {0}".format(out / "notes.zip") in capsys.readouterr().out
