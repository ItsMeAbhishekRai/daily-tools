import json
import os
import pathlib
import zipfile

import folderbackup_main as cli


def make_tree(root: pathlib.Path):
    """A small folder to back up: two files and a subfolder."""
    (root / "docs").mkdir(parents=True)
    (root / "index.html").write_text("<h1>hi</h1>\n", encoding="utf-8")
    (root / "docs" / "notes.txt").write_text("notes\n", encoding="utf-8")
    return root


def test_human_bytes_scales():
    assert cli.human_bytes(0) == "0 B"
    assert cli.human_bytes(999) == "999 B"
    assert cli.human_bytes(1024) == "1.0 KB"
    assert cli.human_bytes(1536) == "1.5 KB"
    assert cli.human_bytes(1024 * 1024) == "1.0 MB"


def test_sha256_file_matches_hashlib(tmp_path):
    import hashlib
    target = tmp_path / "a.txt"
    target.write_bytes(b"daily-tools\n")
    assert cli.sha256_file(target) == hashlib.sha256(b"daily-tools\n").hexdigest()


def test_safe_arcname_normalises():
    assert cli.safe_arcname("a/b.txt") == "a/b.txt"
    assert cli.safe_arcname("./a//b.txt") == "a/b.txt"
    assert cli.safe_arcname("a\\b.txt") == "a/b.txt"


def test_safe_arcname_refuses_traversal():
    for bad in ("../etc/passwd", "a/../../b", "/etc/passwd", "", "C:/windows"):
        try:
            cli.safe_arcname(bad)
        except cli.BackupError:
            continue
        raise AssertionError("{0!r} should have been refused".format(bad))


def test_unsafe_member_flags_zip_slip():
    assert cli.unsafe_member("a/b.txt") is None
    assert cli.unsafe_member("../evil.sh") == "parent-directory escape"
    assert cli.unsafe_member("/etc/passwd") == "absolute path"
    assert cli.unsafe_member("C:/x") == "drive-letter path"
    assert cli.unsafe_member("a\x00b") == "NUL byte in name"
    assert cli.unsafe_member("") == "empty name"


def test_matches_any_covers_name_and_prefix():
    assert cli.matches_any("cache/x/y", ["cache"]) is True
    assert cli.matches_any("a/b.pyc", ["*.pyc"]) is True
    assert cli.matches_any("a/b.txt", ["*.pyc"]) is False


def test_collect_files_is_sorted_and_relative(tmp_path):
    root = make_tree(tmp_path / "site")
    files, skipped, errors = cli.collect_files(root)
    assert [rel for rel, _, _, _ in files] == ["docs/notes.txt", "index.html"]
    assert skipped == {"symlink": [], "special": [], "excluded": []}
    assert errors == []


def test_collect_files_honours_excludes(tmp_path):
    root = make_tree(tmp_path / "site")
    (root / "cache").mkdir()
    (root / "cache" / "big.bin").write_bytes(b"x" * 32)
    files, skipped, _ = cli.collect_files(root, excludes=["cache", "*.html"])
    assert [rel for rel, _, _, _ in files] == ["docs/notes.txt"]
    assert "cache/" in skipped["excluded"]
    assert "index.html" in skipped["excluded"]


def test_symlinks_are_reported_not_followed(tmp_path):
    root = make_tree(tmp_path / "site")
    outside = tmp_path / "secret.txt"
    outside.write_text("do not archive me\n", encoding="utf-8")
    os.symlink(str(outside), str(root / "link.txt"))
    os.symlink(str(tmp_path), str(root / "linkdir"))
    files, skipped, _ = cli.collect_files(root)
    assert [rel for rel, _, _, _ in files] == ["docs/notes.txt", "index.html"]
    assert "link.txt" in skipped["symlink"]
    assert "linkdir/" in skipped["symlink"]


def test_special_files_are_skipped(tmp_path):
    root = make_tree(tmp_path / "site")
    fifo = root / "pipe"
    os.mkfifo(str(fifo))
    files, skipped, _ = cli.collect_files(root)
    assert [rel for rel, _, _, _ in files] == ["docs/notes.txt", "index.html"]
    assert "pipe" in skipped["special"]


def test_max_files_is_enforced(tmp_path):
    root = make_tree(tmp_path / "site")
    try:
        cli.collect_files(root, max_files=1)
    except cli.BackupError as exc:
        assert "max-files" in str(exc)
    else:
        raise AssertionError("max_files was not enforced")


def test_create_backup_writes_a_manifest(tmp_path):
    root = make_tree(tmp_path / "site")
    out = tmp_path / "backup.zip"
    report = cli.create_backup(root, out)
    assert out.is_file()
    assert report["files"] == 2
    assert report["manifest_entries"] == 2
    assert len(report["sha256"]) == 64
    assert report["errors"] == []
    with zipfile.ZipFile(str(out)) as archive:
        names = archive.namelist()
        assert cli.MANIFEST_NAME in names
        manifest = cli.read_manifest(archive)
    assert set(manifest) == {"docs/notes.txt", "index.html"}


def test_create_backup_roundtrips_content(tmp_path):
    root = make_tree(tmp_path / "site")
    out = tmp_path / "backup.zip"
    cli.create_backup(root, out)
    with zipfile.ZipFile(str(out)) as archive:
        assert archive.read("index.html") == b"<h1>hi</h1>\n"
        assert archive.read("docs/notes.txt") == b"notes\n"


def test_create_backup_refuses_to_overwrite(tmp_path):
    root = make_tree(tmp_path / "site")
    out = tmp_path / "backup.zip"
    cli.create_backup(root, out)
    try:
        cli.create_backup(root, out)
    except cli.BackupError as exc:
        assert "--force" in str(exc)
    else:
        raise AssertionError("an existing archive was overwritten")


def test_force_replaces_an_existing_archive(tmp_path):
    root = make_tree(tmp_path / "site")
    out = tmp_path / "backup.zip"
    cli.create_backup(root, out)
    (root / "new.txt").write_text("new\n", encoding="utf-8")
    report = cli.create_backup(root, out, force=True)
    assert report["files"] == 3
    with zipfile.ZipFile(str(out)) as archive:
        assert "new.txt" in archive.namelist()


def test_max_bytes_is_enforced(tmp_path):
    root = make_tree(tmp_path / "site")
    try:
        cli.create_backup(root, tmp_path / "b.zip", max_bytes=1)
    except cli.BackupError as exc:
        assert "limit" in str(exc)
    else:
        raise AssertionError("max_bytes was not enforced")
    assert not (tmp_path / "b.zip").exists()


def test_dry_run_writes_nothing(tmp_path):
    root = make_tree(tmp_path / "site")
    out = tmp_path / "backup.zip"
    report = cli.create_backup(root, out, dry_run=True)
    assert report["plan"] == ["docs/notes.txt", "index.html"]
    assert not out.exists()


def test_no_part_file_is_left_behind(tmp_path):
    root = make_tree(tmp_path / "site")
    cli.create_backup(root, tmp_path / "backup.zip")
    assert list(tmp_path.glob("*.part")) == []


def test_backup_of_a_folder_containing_the_archive(tmp_path):
    root = make_tree(tmp_path / "site")
    out = root / "backup.zip"
    report = cli.create_backup(root, out)
    assert report["files"] == 2
    with zipfile.ZipFile(str(out)) as archive:
        assert "backup.zip" not in archive.namelist()


def test_force_backup_does_not_archive_the_old_archive(tmp_path):
    root = make_tree(tmp_path / "site")
    out = root / "backup.zip"
    cli.create_backup(root, out)
    report = cli.create_backup(root, out, force=True)
    assert report["files"] == 2
    assert report["manifest_entries"] == 2


def test_compression_note_reads_both_ways():
    assert cli.compression_note(1000, 250) == "75% smaller"
    assert cli.compression_note(1000, 1250) == "25% larger"
    assert cli.compression_note(1000, 1000) == "same size"
    assert cli.compression_note(0, 0) == "nothing to compress"


def test_verify_accepts_a_good_archive(tmp_path):
    root = make_tree(tmp_path / "site")
    out = tmp_path / "backup.zip"
    cli.create_backup(root, out)
    result = cli.verify_archive(out)
    assert result["ok"] is True
    assert result["checked"] == 2
    assert result["has_manifest"] is True
    assert result["missing"] == result["mismatched"] == result["extra"] == []


def test_verify_detects_changed_content(tmp_path):
    root = make_tree(tmp_path / "site")
    out = tmp_path / "backup.zip"
    cli.create_backup(root, out)
    rewritten = tmp_path / "tampered.zip"
    with zipfile.ZipFile(str(out)) as source, zipfile.ZipFile(str(rewritten), "w") as dest:
        for info in source.infolist():
            data = source.read(info.filename)
            if info.filename == "index.html":
                data = b"<h1>changed</h1>\n"
            dest.writestr(info, data)
    result = cli.verify_archive(rewritten)
    assert result["ok"] is False
    assert result["mismatched"] == ["index.html"]


def test_verify_detects_missing_and_unlisted_files(tmp_path):
    out = tmp_path / "odd.zip"
    with zipfile.ZipFile(str(out), "w") as archive:
        archive.writestr("kept.txt", "kept\n")
        archive.writestr("added-later.txt", "x\n")
        archive.writestr(cli.MANIFEST_NAME,
                         "{0}  kept.txt\n{1}  gone.txt\n".format("0" * 64, "1" * 64))
    result = cli.verify_archive(out)
    assert result["ok"] is False
    assert "gone.txt" in result["missing"]
    assert "kept.txt" in result["mismatched"]
    assert result["extra"] == ["added-later.txt"]


def test_verify_flags_unsafe_member_names(tmp_path):
    out = tmp_path / "evil.zip"
    with zipfile.ZipFile(str(out), "w") as archive:
        archive.writestr("../escape.txt", "x")
        archive.writestr(cli.MANIFEST_NAME, "")
    result = cli.verify_archive(out)
    assert result["ok"] is False
    assert result["unsafe"][0]["problem"] == "parent-directory escape"


def test_verify_without_a_manifest_says_so(tmp_path):
    out = tmp_path / "plain.zip"
    with zipfile.ZipFile(str(out), "w") as archive:
        archive.writestr("a.txt", "a\n")
    result = cli.verify_archive(out)
    assert result["ok"] is False
    assert result["has_manifest"] is False
    assert any("cannot be verified" in message for message in result["errors"])


def test_verify_rejects_a_non_zip(tmp_path):
    out = tmp_path / "notazip.zip"
    out.write_text("nope\n", encoding="utf-8")
    try:
        cli.verify_archive(out)
    except cli.BackupError as exc:
        assert "not a zip file" in str(exc)
    else:
        raise AssertionError("a non-zip was accepted")


def test_list_archive_reports_each_file(tmp_path):
    root = make_tree(tmp_path / "site")
    out = tmp_path / "backup.zip"
    cli.create_backup(root, out)
    rows = cli.list_archive(out)
    assert [row["name"] for row in rows] == ["docs/notes.txt", "index.html"]
    assert all(row["size"] >= 0 for row in rows)


def test_default_output_name_is_safe(tmp_path):
    name = cli.default_output(tmp_path / "my site!")
    assert name.startswith("backup-my-site-")
    assert name.endswith(".zip")
    assert " " not in name and "!" not in name


def test_render_backup_and_verify_mention_the_result(tmp_path):
    root = make_tree(tmp_path / "site")
    out = tmp_path / "backup.zip"
    report = cli.create_backup(root, out)
    text = cli.render_backup(report)
    assert "complete" in text
    assert report["sha256"] in text
    assert "OK" in cli.render_verify(cli.verify_archive(out))


def test_main_backup_and_verify_exit_zero(tmp_path, capsys):
    root = make_tree(tmp_path / "site")
    out = tmp_path / "backup.zip"
    assert cli.main(["backup", str(root), "-o", str(out)]) == 0
    assert cli.main(["verify", str(out)]) == 0
    assert cli.main(["list", str(out)]) == 0
    assert "folderbackup: wrote" in capsys.readouterr().out


def test_main_missing_folder_exits_two(tmp_path, capsys):
    assert cli.main(["backup", str(tmp_path / "nope")]) == 2
    assert "not a folder" in capsys.readouterr().err


def test_main_bad_max_mb_exits_two(tmp_path, capsys):
    root = make_tree(tmp_path / "site")
    assert cli.main(["backup", str(root), "--max-mb", "0"]) == 2
    assert "--max-mb" in capsys.readouterr().err


def test_main_verify_failure_exits_one(tmp_path, capsys):
    out = tmp_path / "plain.zip"
    with zipfile.ZipFile(str(out), "w") as archive:
        archive.writestr("a.txt", "a\n")
    assert cli.main(["verify", str(out)]) == 1
    assert "FAILED" in capsys.readouterr().out


def test_main_no_command_prints_help(capsys):
    assert cli.main([]) == 2
    assert "backup" in capsys.readouterr().out


def test_meta_json_demo_is_argv_arrays():
    meta = json.loads((pathlib.Path(__file__).resolve().parent.parent / "meta.json").read_text())
    assert meta["name"] == "folderbackup"
    for entry in meta["demo"]:
        assert isinstance(entry, list) and entry
        assert all(isinstance(part, str) for part in entry)
    assert isinstance(meta["demo_fixture"], list)
