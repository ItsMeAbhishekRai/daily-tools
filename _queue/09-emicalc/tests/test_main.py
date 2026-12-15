import pytest

import emicalc_main as cli


def test_emi_is_in_the_expected_range():
    # 5 lakh at 9.5% for 60 months is about 10,501 a month
    assert 10500.0 <= cli.emi(500000, 9.5, 60) <= 10505.0


def test_emi_clears_the_loan_exactly():
    payment = cli.emi(500000, 9.5, 60)
    _payment, rows = cli.amortise(500000, 9.5, 60)
    assert rows[-1]["balance"] < 1.0
    assert payment > 0


def test_zero_interest_is_principal_divided_by_months():
    assert cli.emi(120000, 0, 24) == 5000.0


def test_total_interest_is_positive():
    data = cli.summary(500000, 9.5, 60)
    assert data["total_interest"] > 0
    assert data["total_payment"] == pytest.approx(data["emi"] * 60, abs=0.01)


def test_zero_interest_has_no_interest():
    data = cli.summary(120000, 0, 24)
    assert data["total_interest"] == pytest.approx(0, abs=0.01)


def test_schedule_ends_at_zero_balance():
    data = cli.summary(500000, 9.5, 60)
    assert data["schedule"][-1]["balance"] < 1.0
    assert len(data["schedule"]) == 5


def test_schedule_covers_an_odd_tenure():
    data = cli.summary(300000, 8.5, 30)
    assert len(data["schedule"]) == 3
    assert data["schedule"][-1]["year"] == 3


def test_bad_tenure_is_rejected():
    with pytest.raises(ValueError):
        cli.emi(1000, 10, 0)


def test_negative_principal_is_rejected():
    with pytest.raises(ValueError):
        cli.emi(-1, 10, 12)


def test_main_prints_the_table(capsys):
    assert cli.main(["500000", "--rate", "9.5", "--months", "60", "--schedule"]) == 0
    out = capsys.readouterr().out
    assert "emi" in out and "BALANCE" in out


def test_main_rejects_bad_tenure(capsys):
    assert cli.main(["500000", "--months", "0"]) == 2


# --- regression tests for DT-20261215-027 and -028 --------------------------

def test_large_rate_is_rejected(capsys):
    """Used to raise an uncaught OverflowError."""
    assert cli.main(["500000", "-r", "100000", "-m", "360"]) == 2
    assert "rate" in capsys.readouterr().err


def test_absurd_tenure_is_rejected(capsys):
    """3,000,000 months printed a 250,000-year loan as valid."""
    assert cli.main(["500000", "-m", "3000000"]) == 2
    assert "1200" in capsys.readouterr().err


def test_normal_loan_still_works():
    assert cli.main(["500000", "-r", "9.5", "-m", "60"]) == 0
