from datetime import date

import pytest

import agecalc_main as cli


def test_parse_date_accepts_iso():
    assert cli.parse_date("1995-04-12") == date(1995, 4, 12)


def test_parse_date_rejects_junk():
    with pytest.raises(ValueError):
        cli.parse_date("12/04/1995")


def test_simple_age():
    result = cli.age(date(2000, 1, 1), date(2026, 1, 1))
    assert result["years"] == 26
    assert result["months"] == 0
    assert result["days"] == 0


def test_age_counts_months_and_days():
    result = cli.age(date(2000, 1, 10), date(2026, 3, 5))
    assert (result["years"], result["months"], result["days"]) == (26, 1, 23)


def test_month_end_clamps():
    # 31 January + 1 month is 28 February, so this is exactly one month
    result = cli.age(date(2001, 1, 31), date(2001, 2, 28))
    assert result["years"] == 0
    assert result["months"] == 1
    assert result["days"] == 0


def test_days_are_counted_inside_a_month():
    result = cli.age(date(2001, 2, 1), date(2001, 2, 15))
    assert (result["years"], result["months"], result["days"]) == (0, 0, 14)


def test_leap_day_birthday_in_a_common_year():
    result = cli.age(date(2000, 2, 29), date(2026, 3, 1))
    assert result["years"] == 26
    assert result["months"] == 0
    assert result["days"] == 0


def test_next_birthday_today_counts_as_today():
    assert cli.next_birthday(date(1990, 12, 15), date(2026, 12, 15)) == date(2026, 12, 15)


def test_next_birthday_rolls_to_next_year():
    result = cli.age(date(1990, 1, 5), date(2026, 12, 15))
    assert result["next_birthday"] == "2027-01-05"
    assert result["days_to_next"] == 21


def test_weekday_is_reported():
    assert cli.age(date(2000, 1, 1), date(2026, 1, 1))["weekday"] == "Saturday"


def test_future_date_is_rejected():
    with pytest.raises(ValueError):
        cli.age(date(2030, 1, 1), date(2026, 1, 1))


def test_main_prints_a_report(capsys):
    assert cli.main(["--dob", "1995-04-12", "--on", "2026-12-15"]) == 0
    out = capsys.readouterr().out
    assert "age" in out and "next birthday" in out


def test_main_rejects_a_bad_date(capsys):
    assert cli.main(["--dob", "not-a-date"]) == 2
    assert "agecalc:" in capsys.readouterr().err
