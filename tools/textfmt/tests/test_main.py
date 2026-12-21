import textfmt_main as cli

MESSY = "  apple  \nalpha\n\nalpha\n   \nbanana\napple\n\n\ncherry  \n"


def test_trim_removes_surrounding_spaces():
    assert cli.clean("  a  \n  b  ", trim=True) == "a\nb"


def test_duplicates_are_dropped_keeping_the_first():
    assert cli.clean("a\nb\na\n", dedupe=True) == "a\nb"


def test_blank_lines_are_removed():
    assert cli.clean("a\n\n\nb", no_blank=True) == "a\nb"


def test_repeated_blank_lines_collapse_to_one():
    assert cli.clean("a\n\n\nb") == "a\n\nb"


def test_sort_is_case_insensitive():
    assert cli.clean("Beta\nalpha\nGamma", sort=True) == "alpha\nBeta\nGamma"


def test_case_changes():
    assert cli.clean("aBc", case="lower") == "abc"
    assert cli.clean("aBc", case="upper") == "ABC"
    assert cli.clean("a b", case="title") == "A B"


def test_wrap_breaks_at_a_space():
    wrapped = cli.clean("one two three four", wrap_width=10)
    assert all(len(line) <= 10 for line in wrapped.split("\n"))
    assert "one two" in wrapped


def test_wrap_breaks_a_word_longer_than_the_width():
    wrapped = cli.clean("a" * 25, wrap_width=10)
    assert max(len(line) for line in wrapped.split("\n")) == 10


def test_carriage_returns_are_normalised():
    assert cli.clean("a\r\nb\r\n") == "a\nb"


def test_cleanups_compose():
    result = cli.clean(MESSY, trim=True, dedupe=True, no_blank=True)
    assert result == "apple\nalpha\nbanana\ncherry"


def test_main_reads_a_file(tmp_path, capsys):
    target = tmp_path / "messy.txt"
    target.write_text(MESSY)
    assert cli.main([str(target), "--trim", "--dedupe", "--no-blank"]) == 0
    assert capsys.readouterr().out.strip() == "apple\nalpha\nbanana\ncherry"


def test_main_rejects_a_missing_file(capsys):
    assert cli.main(["/nope/missing.txt"]) == 2


def test_main_rejects_a_tiny_wrap(tmp_path, capsys):
    target = tmp_path / "a.txt"
    target.write_text("hello")
    assert cli.main([str(target), "--wrap", "3"]) == 2
