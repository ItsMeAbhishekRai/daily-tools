import passaudit_main as cli


def test_charset_size_counts_each_class():
    assert cli.charset_size("abc") == 26
    assert cli.charset_size("abcD") == 52
    assert cli.charset_size("abcD1") == 62
    assert cli.charset_size("abcD1!") == 95


def test_entropy_grows_with_length():
    assert cli.entropy("abcdefgh") < cli.entropy("abcdefghijklmnop")


def test_entropy_of_empty_is_zero():
    assert cli.entropy("") == 0.0


def test_common_password_scores_zero():
    result = cli.audit("password")
    assert result["score"] == 0
    assert any("common" in issue for issue in result["issues"])


def test_short_password_is_weak():
    result = cli.audit("Ab1!")
    assert result["score"] <= 1
    assert any("8 characters" in issue for issue in result["issues"])


def test_long_random_password_is_strong():
    result = cli.audit("v7Kq2!mZx9#Lp4Rt")
    assert result["score"] >= 3
    assert result["verdict"] in {"strong", "very strong"}


def test_sequences_are_detected():
    assert cli.has_sequence("qwertyui") is True
    assert cli.has_sequence("aa11bb22") is False


def test_repeats_are_detected():
    assert cli.has_repeat("aaa12345") is True
    assert cli.has_repeat("abababab") is False


def test_sequence_costs_points():
    result = cli.audit("abcdefghijkl")
    assert any("sequence" in issue for issue in result["issues"])
    assert result["score"] <= 2


def test_advice_is_given_for_weak_passwords():
    assert cli.audit("1234")["advice"]


def test_render_mentions_the_verdict():
    text = cli.render(cli.audit("password"))
    assert "very weak" in text
    assert "WHY IT LOSES POINTS" in text


def test_main_exit_code_reflects_strength(capsys):
    assert cli.main(["password"]) == 1
    assert cli.main(["v7Kq2!mZx9#Lp4Rt"]) == 0


def test_main_without_a_password_is_an_error(capsys):
    assert cli.main([]) == 2
