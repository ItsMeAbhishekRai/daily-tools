import hashcheck_main as cli

ABC = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
EMPTY = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"


def test_sha256_known_vectors(tmp_path):
    target = tmp_path / "abc.txt"
    target.write_bytes(b"abc")
    assert cli.sha256_of(str(target)) == ABC
    blank = tmp_path / "empty.txt"
    blank.write_bytes(b"")
    assert cli.sha256_of(str(blank)) == EMPTY


def test_parse_manifest_handles_real_sha256sum_output():
    text = "# a comment\n{0}  a.txt\n{1} *b.txt\n\nnot a line\n".format(ABC, EMPTY)
    assert cli.parse_manifest(text) == [(ABC, "a.txt"), (EMPTY, "b.txt")]


def test_parse_manifest_skips_bad_digests():
    assert cli.parse_manifest("deadbeef  short.txt") == []


def test_build_and_verify_round_trip(tmp_path):
    (tmp_path / "one.txt").write_bytes(b"abc")
    (tmp_path / "two.txt").write_bytes(b"")
    manifest = cli.build_manifest(["one.txt", "two.txt"], str(tmp_path))
    assert manifest.splitlines()[0].endswith("one.txt")
    results, failures = cli.verify(cli.parse_manifest(manifest), str(tmp_path))
    assert failures == 0
    assert [r["status"] for r in results] == ["ok", "ok"]


def test_verify_detects_a_changed_file(tmp_path):
    target = tmp_path / "one.txt"
    target.write_bytes(b"abc")
    manifest = cli.build_manifest(["one.txt"], str(tmp_path))
    target.write_bytes(b"tampered")
    results, failures = cli.verify(cli.parse_manifest(manifest), str(tmp_path))
    assert failures == 1
    assert results[0]["status"] == "mismatch"
    assert results[0]["expected"] == ABC


def test_verify_reports_missing_files(tmp_path):
    results, failures = cli.verify([(ABC, "gone.txt")], str(tmp_path))
    assert failures == 1
    assert results[0]["status"] == "missing"


def test_render_shows_the_reason_for_a_mismatch(tmp_path):
    text = cli.render([{"file": "x", "status": "mismatch", "expected": ABC, "actual": EMPTY}])
    assert "FAIL" in text
    assert ABC in text and EMPTY in text


def test_main_create_then_verify(tmp_path, capsys, monkeypatch):
    (tmp_path / "a.txt").write_bytes(b"abc")
    manifest = tmp_path / "sums.txt"
    monkeypatch.chdir(tmp_path)
    assert cli.main(["--create", "a.txt"]) == 0
    manifest.write_text(capsys.readouterr().out)
    assert cli.main(["-f", str(manifest), "-q"]) == 0
    assert "1 checked, 0 failed" in capsys.readouterr().out


def test_main_without_checksums_is_an_error(tmp_path):
    empty = tmp_path / "empty.txt"
    empty.write_text("")
    assert cli.main(["-f", str(empty)]) == 2


# --- regression tests for DT-20261215-048 -----------------------------------

def test_malformed_manifest_lines_are_refused(tmp_path):
    """A short digest and a garbage line must not verify as clean."""
    good = tmp_path / "a.bin"
    good.write_text("hello\n")
    digest = cli.sha256_of(str(good))
    manifest = tmp_path / "SHA256SUMS"
    manifest.write_text(
        "{0}  a.bin\n".format(digest)
        + "deadbeef  truncated.bin\n"
        + "garbage line with no digest\n")
    assert cli.main(["-f", str(manifest), "-d", str(tmp_path)]) == 2


def test_manifest_line_numbers_are_reported(tmp_path, capsys):
    manifest = tmp_path / "m"
    manifest.write_text("nonsense\n")
    cli.main(["-f", str(manifest)])
    err = capsys.readouterr().err
    assert "could not be parsed" in err
    assert "line 1" in err


def test_clean_manifest_still_verifies(tmp_path):
    good = tmp_path / "a.bin"
    good.write_text("hello\n")
    digest = cli.sha256_of(str(good))
    manifest = tmp_path / "m"
    manifest.write_text("# comment\n{0}  a.bin\n".format(digest))
    assert cli.main(["-f", str(manifest), "-d", str(tmp_path)]) == 0
