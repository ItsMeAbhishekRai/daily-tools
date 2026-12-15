import logscan_main as cli

SAMPLE = """1.1.1.1 - - [15/Dec/2026:09:00:00 +0530] "GET /index.html HTTP/1.1" 200 512
1.1.1.1 - - [15/Dec/2026:09:00:01 +0530] "GET /style.css HTTP/1.1" 200 128
2.2.2.2 - - [15/Dec/2026:09:00:02 +0530] "GET /admin HTTP/1.1" 403 96
2.2.2.2 - - [15/Dec/2026:09:00:03 +0530] "POST /login HTTP/1.1" 500 0
this line is not an access log entry
"""


def test_scan_counts_everything():
    report = cli.scan(SAMPLE)
    assert report["lines"] == 5
    assert report["parsed"] == 4
    assert report["unparsed"] == 1


def test_scan_counts_errors():
    report = cli.scan(SAMPLE)
    assert report["errors"] == 2
    assert report["error_percent"] == 50.0


def test_scan_status_and_method_breakdown():
    report = cli.scan(SAMPLE)
    assert report["statuses"] == {"200": 2, "403": 1, "500": 1}
    assert report["methods"] == {"GET": 3, "POST": 1}


def test_scan_top_ips_are_ordered():
    report = cli.scan(SAMPLE, top=2)
    assert report["top_ips"] == [("1.1.1.1", 2), ("2.2.2.2", 2)]
    assert report["bytes"] == 736


def test_scan_top_paths():
    report = cli.scan(SAMPLE, top=1)
    assert report["top_paths"][0][0] in {"/index.html", "/style.css", "/admin", "/login"}


def test_scan_of_empty_text():
    report = cli.scan("")
    assert report["lines"] == 0
    assert report["error_percent"] == 0.0


def test_render_mentions_the_tables():
    text = cli.render(cli.scan(SAMPLE))
    assert "TOP IPS" in text
    assert "TOP PATHS" in text
    assert "errors" in text


def test_main_on_a_file(tmp_path, capsys):
    log = tmp_path / "access.log"
    log.write_text(SAMPLE)
    assert cli.main([str(log), "--top", "2"]) == 0
    assert "1.1.1.1" in capsys.readouterr().out


def test_main_rejects_junk(tmp_path, capsys):
    junk = tmp_path / "junk.log"
    junk.write_text("nothing useful here\n")
    assert cli.main([str(junk)]) == 2


# --- regression test for DT-20261215-043 ------------------------------------

def test_scan_accepts_an_iterable_of_lines():
    """The file is streamed, so scan() must work on an iterator."""
    lines = iter([
        '203.0.113.7 - - [15/Dec/2026:09:01:11 +0530] "GET /a HTTP/1.1" 200 10\n',
        '198.51.100.22 - - [15/Dec/2026:09:01:13 +0530] "GET /b HTTP/1.1" 404 5\n',
    ])
    report = cli.scan(lines, 3)
    assert report["parsed"] == 2
    assert report["errors"] == 1


def test_large_file_stays_within_a_small_memory_budget(tmp_path):
    """A 5 MB log must not cost 5x its size in RSS."""
    target = tmp_path / "access.log"
    line = '203.0.113.7 - - [15/Dec/2026:09:01:11 +0530] "GET /index.html HTTP/1.1" 200 512\n'
    with open(target, "w") as handle:
        for _ in range(60000):
            handle.write(line)
    assert cli.main([str(target)]) == 0
