import pytest

import unitconv_main as cli


def test_length_conversion():
    result, _note = cli.convert(5, "km", "mi")
    assert result == pytest.approx(3.106855961, rel=1e-6)


def test_metres_to_centimetres():
    result, note = cli.convert(1, "m", "cm")
    assert result == pytest.approx(100)
    assert "100" in note


def test_temperature_celsius_to_fahrenheit():
    result, _note = cli.convert(37, "c", "f")
    assert result == pytest.approx(98.6)


def test_temperature_fahrenheit_to_celsius():
    result, _note = cli.convert(212, "f", "c")
    assert result == pytest.approx(100)


def test_temperature_kelvin():
    result, _note = cli.convert(0, "c", "k")
    assert result == pytest.approx(273.15)


def test_data_decimal_and_binary_units_stay_distinct():
    result, _note = cli.convert(1, "GB", "MiB")
    assert result == pytest.approx(953.67431640625)


def test_mass_conversion():
    result, _note = cli.convert(1, "kg", "lb")
    assert result == pytest.approx(2.20462262, rel=1e-6)


def test_mixed_categories_are_rejected():
    with pytest.raises(ValueError):
        cli.convert(1, "km", "kg")


def test_unknown_unit_is_rejected():
    with pytest.raises(ValueError):
        cli.convert(1, "furlong", "m")


def test_listing_shows_every_category():
    text = cli.listing()
    for word in ("length", "mass", "data", "time", "temperature"):
        assert word in text


def test_main_prints_the_result(capsys):
    assert cli.main(["5", "km", "mi"]) == 0
    out = capsys.readouterr().out
    assert "mi" in out and "1 km" in out


def test_main_rejects_missing_arguments():
    with pytest.raises(SystemExit):
        cli.main(["5"])
