import passaudit_main as cli


def test_charset_size_counts_each_class():
    assert cli.charset_size("abc") == 26
    assert cli.charset_size("abcD") == 52
    assert cli.charset_size("abcD1") == 62
    assert cli.charset_size("abcD1!") == 95


def test_entropy_grows_with_length():
    # Use strings with no sequence or repeat: those are capped by design
    # (DT-20261215-036), so they would not demonstrate growth.
    assert cli.entropy("kxvqmtzp") < cli.entropy("kxvqmtzprjwhbnfd")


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
    # DT-20261215-037: argv now needs an explicit opt-in.
    assert cli.main(["password", "--allow-argv"]) == 1
    assert cli.main(["v7Kq2!mZx9#Lp4Rt", "--allow-argv"]) == 0


def test_argv_without_opt_in_is_refused(capsys):
    """The password must not be accepted from argv by default."""
    assert cli.main(["SuperSecret123!"]) == 2
    err = capsys.readouterr().err
    assert "--stdin" in err and "--allow-argv" in err
    assert "SuperSecret123!" not in err


def test_argv_opt_in_warns(capsys):
    cli.main(["v7Kq2!mZx9#Lp4Rt", "--allow-argv"])
    err = capsys.readouterr().err
    assert "visible in the process list" in err
    assert "v7Kq2!mZx9#Lp4Rt" not in err


def test_main_without_a_password_is_an_error(capsys):
    assert cli.main([]) == 2


# --- regression tests for DT-20261215-036 -----------------------------------

def test_repeated_characters_are_not_strong():
    """Twelve identical characters used to score 56.4 bits and 'fair'."""
    result = cli.audit("aaaaaaaaaaaa")
    assert result["entropy_bits"] < 20, result["entropy_bits"]
    assert result["verdict"] in ("weak", "very weak"), result["verdict"]


def test_sequence_is_not_strong():
    result = cli.audit("abcdefghijkl")
    assert result["entropy_bits"] < 40
    assert result["score"] <= 1


def test_a_genuinely_random_password_still_scores_well():
    result = cli.audit("v7Kq2!mZx9#Lp4Rt")
    assert result["score"] >= 3


def test_entropy_is_labelled_an_upper_bound():
    assert cli.audit("v7Kq2!mZx9#Lp4Rt")["entropy_is_upper_bound"] is True


def test_the_password_is_never_in_the_output(capsys):
    cli.main(["v7Kq2!mZx9#Lp4Rt", "--allow-argv", "--json"])
    out = capsys.readouterr()
    assert "v7Kq2!mZx9#Lp4Rt" not in out.out
    assert "v7Kq2!mZx9#Lp4Rt" not in out.err
