import string

import pytest

import passgen_main as cli


def test_generate_has_the_requested_length():
    assert len(cli.generate(24)) == 24
    assert len(cli.generate(8)) == 8


def test_generate_contains_every_class():
    secret = cli.generate(40)
    assert any(c in string.ascii_lowercase for c in secret)
    assert any(c in string.ascii_uppercase for c in secret)
    assert any(c in string.digits for c in secret)
    assert any(c in cli.SYMBOLS for c in secret)


def test_generate_avoids_ambiguous_characters_by_default():
    for _ in range(20):
        secret = cli.generate(30)
        assert not any(char in cli.AMBIGUOUS for char in secret)


def test_generate_can_keep_ambiguous_characters():
    joined = "".join(cli.generate(30, avoid_ambiguous=False) for _ in range(40))
    assert any(char in cli.AMBIGUOUS for char in joined)


def test_generate_rejects_short_lengths():
    with pytest.raises(ValueError):
        cli.generate(3)


def test_generate_without_symbols_has_no_symbols():
    secret = cli.generate(30, symbols=False)
    assert not any(char in cli.SYMBOLS for char in secret)


def test_two_passwords_differ():
    assert cli.generate(20) != cli.generate(20)


def test_passphrase_word_count_and_separator():
    phrase = cli.passphrase(5, ".")
    assert phrase.count(".") == 4
    assert all(word.lower() in [w.lower() for w in cli.WORDS] for word in phrase.split("."))


def test_passphrase_needs_two_words():
    with pytest.raises(ValueError):
        cli.passphrase(1)


def test_entropy_grows_with_length():
    assert cli.entropy_bits(62, 20) > cli.entropy_bits(62, 10)
    assert cli.entropy_bits(1, 20) == 0.0


def test_password_entropy_and_verdict():
    assert cli.password_entropy(20) > 100
    assert cli.verdict(40) == "weak"
    assert cli.verdict(60) == "ok"
    assert cli.verdict(80) == "strong"
    assert cli.verdict(120) == "very strong"


def test_main_prints_the_secret(capsys):
    assert cli.main(["--length", "16", "--no-entropy"]) == 0
    assert len(capsys.readouterr().out.strip()) == 16


def test_main_prints_entropy_by_default(capsys):
    assert cli.main(["--length", "16"]) == 0
    assert "bits" in capsys.readouterr().out


def test_main_count(capsys):
    assert cli.main(["--count", "3", "--no-entropy"]) == 0
    assert len(capsys.readouterr().out.strip().splitlines()) == 3


def test_main_phrase(capsys):
    assert cli.main(["--phrase", "4", "--no-entropy"]) == 0
    assert capsys.readouterr().out.strip().count("-") == 3


def test_main_rejects_bad_count(capsys):
    assert cli.main(["--count", "0"]) == 2


# --- regression test for DT-20261215-042 ------------------------------------

def test_phrase_zero_is_rejected(capsys):
    """`--phrase 0` used to be treated as absent and generated a password."""
    assert cli.main(["--phrase", "0"]) == 2
    assert "two words" in capsys.readouterr().err
