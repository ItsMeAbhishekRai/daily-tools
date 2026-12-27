import io
import json
import sys
from decimal import Decimal

import pytest

import currency_main as cli

WRAPPED = """{
  "base": "USD",
  "date": "2026-12-26",
  "rates": {"USD": 1, "INR": 84.2, "EUR": 0.92, "GBP": 0.79, "JPY": 157.5}
}
"""


def write(tmp_path, text, name="rates.json"):
    target = tmp_path / name
    target.write_text(text, encoding="utf-8")
    return str(target)


def rates_from(text):
    return cli.parse_rates(json.loads(text, parse_float=Decimal, parse_int=Decimal))


# --- the rates file ---------------------------------------------------------

def test_wrapped_file_is_read():
    info = rates_from(WRAPPED)
    assert info["base"] == "USD"
    assert info["date"] == "2026-12-26"
    assert info["rates"]["INR"] == Decimal("84.2")
    assert info["rates"]["USD"] == Decimal("1")


def test_flat_file_is_accepted():
    info = cli.parse_rates({"USD": Decimal(1), "INR": Decimal("84.2")})
    assert info["base"] is None
    assert info["date"] is None
    assert sorted(info["rates"]) == ["INR", "USD"]


def test_codes_are_case_insensitive():
    info = cli.parse_rates({"usd": Decimal(1), "inr": Decimal("84.2")})
    assert sorted(info["rates"]) == ["INR", "USD"]


def test_duplicate_code_in_different_case_is_rejected():
    with pytest.raises(cli.CurrencyError) as exc:
        cli.parse_rates({"usd": Decimal(1), "USD": Decimal(1)})
    assert "twice" in str(exc.value)


def test_duplicate_json_key_is_rejected(tmp_path):
    path = write(tmp_path, '{"USD": 1, "INR": 84.2, "INR": 85}')
    with pytest.raises(cli.CurrencyError) as exc:
        cli.read_rates(path)
    assert "duplicate key" in str(exc.value)


def test_bad_code_is_rejected():
    with pytest.raises(cli.CurrencyError) as exc:
        cli.parse_rates({"US": Decimal(1)})
    assert "bad currency code" in str(exc.value)


@pytest.mark.parametrize("value", ["84.2", True, None, [1], {"a": 1}])
def test_non_numeric_rate_is_rejected(value):
    with pytest.raises(cli.CurrencyError) as exc:
        cli.parse_rates({"USD": value})
    assert "must be a JSON number" in str(exc.value)


@pytest.mark.parametrize("value", [Decimal(0), Decimal(-1), Decimal("1e20")])
def test_zero_negative_or_huge_rate_is_rejected(value):
    with pytest.raises(cli.CurrencyError):
        cli.parse_rates({"USD": value})


def test_nan_constant_is_rejected(tmp_path):
    path = write(tmp_path, '{"USD": 1, "INR": NaN}')
    with pytest.raises(cli.CurrencyError) as exc:
        cli.read_rates(path)
    assert "non-finite" in str(exc.value)


def test_infinity_constant_is_rejected(tmp_path):
    path = write(tmp_path, '{"USD": 1, "INR": Infinity}')
    with pytest.raises(cli.CurrencyError):
        cli.read_rates(path)


def test_empty_rates_is_rejected():
    with pytest.raises(cli.CurrencyError):
        cli.parse_rates({"rates": {}})


def test_non_object_is_rejected():
    with pytest.raises(cli.CurrencyError):
        cli.parse_rates([1, 2, 3])


def test_unknown_wrapped_key_is_rejected():
    with pytest.raises(cli.CurrencyError) as exc:
        cli.parse_rates({"rates": {"USD": Decimal(1)}, "sourse": "bank"})
    assert "unknown key" in str(exc.value)


def test_rates_must_be_an_object():
    with pytest.raises(cli.CurrencyError) as exc:
        cli.parse_rates({"rates": [1, 2]})
    assert "'rates' must be an object" in str(exc.value)


@pytest.mark.parametrize("bad", ["26-12-2026", "2026-02-30", "yesterday", 20261226])
def test_bad_date_is_rejected(bad):
    with pytest.raises(cli.CurrencyError):
        cli.parse_rates({"date": bad, "rates": {"USD": Decimal(1)}})


def test_base_must_be_in_rates():
    with pytest.raises(cli.CurrencyError) as exc:
        cli.parse_rates({"base": "EUR", "rates": {"USD": Decimal(1)}})
    assert "base EUR is not in the rates object" in str(exc.value)


def test_bad_base_is_rejected():
    with pytest.raises(cli.CurrencyError):
        cli.parse_rates({"base": "EURO", "rates": {"USD": Decimal(1)}})


def test_too_many_currencies_is_rejected():
    data = {"rates": {chr(65 + i // 676) + chr(65 + (i // 26) % 26) + chr(65 + i % 26): Decimal(1)
                      for i in range(cli.MAX_CURRENCIES + 1)}}
    with pytest.raises(cli.CurrencyError) as exc:
        cli.parse_rates(data)
    assert "more than" in str(exc.value)


def test_missing_file_is_a_clear_error(tmp_path):
    with pytest.raises(cli.CurrencyError) as exc:
        cli.read_rates(str(tmp_path / "nope.json"))
    assert "cannot read rates file" in str(exc.value)


def test_invalid_json_is_a_clear_error(tmp_path):
    path = write(tmp_path, "{not json")
    with pytest.raises(cli.CurrencyError) as exc:
        cli.read_rates(path)
    assert "not valid JSON" in str(exc.value)


def test_non_utf8_file_is_rejected(tmp_path):
    path = tmp_path / "rates.json"
    path.write_bytes(b"\xff\xfe{}")
    with pytest.raises(cli.CurrencyError) as exc:
        cli.read_rates(str(path))
    assert "UTF-8" in str(exc.value)


def test_oversized_file_is_refused(tmp_path):
    path = tmp_path / "rates.json"
    path.write_text('{"USD": 1, "INR": 84.2}' + " " * cli.MAX_RATES_BYTES, encoding="utf-8")
    with pytest.raises(cli.CurrencyError) as exc:
        cli.read_rates(str(path))
    assert "larger than" in str(exc.value)


def test_rates_can_be_read_from_stdin(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO(WRAPPED))
    info = cli.read_rates("-")
    assert info["rates"]["INR"] == Decimal("84.2")


# --- amounts and codes ------------------------------------------------------

@pytest.mark.parametrize("text,expected", [
    ("100", Decimal("100")),
    ("1250.50", Decimal("1250.50")),
    ("  42  ", Decimal("42")),
    ("0", Decimal("0")),
    ("0.005", Decimal("0.005")),
])
def test_valid_amounts(text, expected):
    assert cli.parse_amount(text) == expected


@pytest.mark.parametrize("text", ["", "   ", "-5", "abc", "1,000", "1e3", "10.", ".5", "1.2.3"])
def test_invalid_amounts(text):
    with pytest.raises(cli.CurrencyError):
        cli.parse_amount(text)


def test_amount_too_long_is_rejected():
    with pytest.raises(cli.CurrencyError) as exc:
        cli.parse_amount("1" * 41)
    assert "too long" in str(exc.value)


def test_amount_too_large_is_rejected():
    with pytest.raises(cli.CurrencyError) as exc:
        cli.parse_amount("9" * 30)
    assert "larger than" in str(exc.value)


def test_code_is_normalised():
    assert cli.normalise_code(" inr ") == "INR"


@pytest.mark.parametrize("text", ["", "US", "USDT", "123", "U$D"])
def test_bad_code(text):
    with pytest.raises(cli.CurrencyError):
        cli.normalise_code(text)


def test_unknown_currency_lists_what_is_known():
    rates = {"USD": Decimal(1), "INR": Decimal("84.2")}
    with pytest.raises(cli.CurrencyError) as exc:
        cli.check_known("XYZ", rates)
    assert "unknown currency XYZ" in str(exc.value)
    assert "INR, USD" in str(exc.value)


# --- conversion -------------------------------------------------------------

def test_usd_to_inr():
    rates = {"USD": Decimal(1), "INR": Decimal("84.2")}
    result, rate = cli.convert(Decimal("100"), "USD", "INR", rates)
    assert result == Decimal("8420.00")
    assert rate == Decimal("84.2")


def test_inr_to_usd_rounds_half_up():
    rates = {"USD": Decimal(1), "INR": Decimal("84.2")}
    result, _ = cli.convert(Decimal("1"), "INR", "USD", rates)
    assert result == Decimal("0.01")  # 0.01187... rounds up


def test_cross_rate_through_any_pair():
    rates = {"USD": Decimal(1), "INR": Decimal("84.2"), "EUR": Decimal("0.92")}
    result, rate = cli.convert(Decimal("92"), "EUR", "INR", rates)
    assert rate == Decimal("84.2") / Decimal("0.92")
    assert result == Decimal("8420.00")


def test_same_currency_is_identity():
    rates = {"USD": Decimal(1)}
    result, rate = cli.convert(Decimal("12.34"), "USD", "USD", rates)
    assert result == Decimal("12.34")
    assert rate == Decimal(1)


def test_zero_amount_converts_to_zero():
    rates = {"USD": Decimal(1), "INR": Decimal("84.2")}
    result, _ = cli.convert(Decimal("0"), "USD", "INR", rates)
    assert result == Decimal("0.00")


def test_absurd_result_is_refused():
    rates = {"USD": Decimal(1), "XBT": Decimal("1e15")}
    with pytest.raises(cli.CurrencyError) as exc:
        cli.convert(Decimal("1e18"), "USD", "XBT", rates)
    assert "larger than" in str(exc.value)


# --- formatting -------------------------------------------------------------

def test_indian_grouping():
    assert cli.group_indian("1234567") == "12,34,567"
    assert cli.group_indian("123") == "123"
    assert cli.group_indian("1234") == "1,234"
    assert cli.group_indian("123456789") == "12,34,56,789"


def test_thousands_grouping():
    assert cli.group_thousands("1234567") == "1,234,567"
    assert cli.group_thousands("123") == "123"


def test_inr_is_grouped_indian_style_and_others_standard():
    assert cli.format_amount(Decimal("1234567.5"), "INR") == "12,34,567.50"
    assert cli.format_amount(Decimal("1234567.5"), "USD") == "1,234,567.50"


def test_rate_formatting_trims_trailing_zeros():
    assert cli.format_rate(Decimal("84.2")) == "84.2"
    assert cli.format_rate(Decimal("1")) == "1"
    assert cli.format_rate(Decimal("0.000123")) == "0.000123"


# --- command line -----------------------------------------------------------

def test_cli_conversion(tmp_path, capsys):
    path = write(tmp_path, WRAPPED)
    code = cli.main(["100", "USD", "INR", "--rates", path])
    out = capsys.readouterr().out
    assert code == 0
    assert "100.00 USD = 8,420.00 INR" in out
    assert "rate: 1 USD = 84.2 INR" in out
    assert "dated 2026-12-26" in out


def test_cli_conversion_lowercase_codes(tmp_path, capsys):
    path = write(tmp_path, WRAPPED)
    code = cli.main(["100", "usd", "inr", "--rates", path])
    assert code == 0
    assert "8,420.00 INR" in capsys.readouterr().out


def test_cli_conversion_json(tmp_path, capsys):
    path = write(tmp_path, WRAPPED)
    code = cli.main(["2500", "INR", "EUR", "--rates", path, "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert code == 0
    assert payload["from"] == "INR"
    assert payload["to"] == "EUR"
    assert payload["amount"] == "2500.00"
    assert payload["result"] == "27.32"
    assert payload["rates_date"] == "2026-12-26"
    assert payload["base"] == "USD"


def test_cli_all(tmp_path, capsys):
    path = write(tmp_path, WRAPPED)
    code = cli.main(["50", "USD", "--all", "--rates", path])
    out = capsys.readouterr().out
    assert code == 0
    assert "50.00 USD in every currency" in out
    assert "INR" in out and "4,210.00" in out
    assert "JPY" in out and "7,875.00" in out


def test_cli_all_json(tmp_path, capsys):
    path = write(tmp_path, WRAPPED)
    code = cli.main(["50", "USD", "--all", "--rates", path, "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert code == 0
    by_code = {row["to"]: row for row in payload["results"]}
    assert by_code["INR"]["result"] == "4210.00"
    assert by_code["USD"]["result"] == "50.00"
    assert sorted(by_code) == ["EUR", "GBP", "INR", "JPY", "USD"]


def test_cli_list(tmp_path, capsys):
    path = write(tmp_path, WRAPPED)
    code = cli.main(["--list", "--rates", path])
    out = capsys.readouterr().out
    assert code == 0
    assert "5 currencies" in out
    assert "USD" in out and "INR" in out


def test_cli_list_json(tmp_path, capsys):
    path = write(tmp_path, WRAPPED)
    code = cli.main(["--list", "--rates", path, "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert code == 0
    assert payload["rates"]["INR"] == "84.2"
    assert payload["base"] == "USD"


def test_cli_flat_rates_file(tmp_path, capsys):
    path = write(tmp_path, '{"USD": 1, "INR": 84.2}', name="flat.json")
    code = cli.main(["10", "USD", "INR", "--rates", path])
    out = capsys.readouterr().out
    assert code == 0
    assert "842.00 INR" in out
    assert "no date, no base" in out


def test_cli_unknown_currency_exits_2(tmp_path, capsys):
    path = write(tmp_path, WRAPPED)
    code = cli.main(["100", "USD", "XYZ", "--rates", path])
    err = capsys.readouterr().err
    assert code == 2
    assert err.startswith("currency:")
    assert "unknown currency XYZ" in err


def test_cli_missing_rates_file_exits_2(tmp_path, capsys):
    code = cli.main(["100", "USD", "INR", "--rates", str(tmp_path / "nope.json")])
    assert code == 2
    assert "cannot read rates file" in capsys.readouterr().err


def test_cli_missing_arguments_exits_2(tmp_path, capsys):
    path = write(tmp_path, WRAPPED)
    code = cli.main(["100", "USD", "--rates", path])
    assert code == 2
    assert "missing: target" in capsys.readouterr().err


def test_cli_bad_amount_exits_2(tmp_path, capsys):
    path = write(tmp_path, WRAPPED)
    code = cli.main(["-5", "USD", "INR", "--rates", path])
    assert code == 2
    assert "zero or positive" in capsys.readouterr().err


def test_cli_list_rejects_positional_args(tmp_path, capsys):
    path = write(tmp_path, WRAPPED)
    code = cli.main(["100", "--list", "--rates", path])
    assert code == 2
    assert "--list takes no" in capsys.readouterr().err


def test_cli_all_rejects_a_target(tmp_path, capsys):
    path = write(tmp_path, WRAPPED)
    code = cli.main(["100", "USD", "INR", "--all", "--rates", path])
    assert code == 2
    assert "do not give a target" in capsys.readouterr().err


def test_cli_all_needs_a_source(tmp_path, capsys):
    path = write(tmp_path, WRAPPED)
    code = cli.main(["100", "--all", "--rates", path])
    assert code == 2
    assert "--all needs an amount and a source" in capsys.readouterr().err


def test_cli_help_exits_zero(capsys):
    with pytest.raises(SystemExit) as exc:
        cli.main(["--help"])
    assert exc.value.code == 0
    assert "rates file you keep" in capsys.readouterr().out
