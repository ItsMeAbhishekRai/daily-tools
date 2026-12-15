from decimal import Decimal

import gstcalc_main as cli


def test_add_gst_at_18_percent():
    base, tax, total = cli.add_gst(1000, 18)
    assert base == Decimal("1000.00")
    assert tax == Decimal("180.00")
    assert total == Decimal("1180.00")


def test_remove_gst_recovers_the_base():
    base, tax, total = cli.remove_gst(1180, 18)
    assert base == Decimal("1000.00")
    assert tax == Decimal("180.00")
    assert total == Decimal("1180.00")


def test_remove_gst_rounds_to_paise():
    base, tax, _total = cli.remove_gst(999, 18)
    assert base + tax == Decimal("999.00")


def test_split_is_exact():
    cgst, sgst = cli.split_tax(Decimal("180.00"))
    assert cgst == Decimal("90.00")
    assert sgst == Decimal("90.00")


def test_split_puts_the_odd_paisa_on_sgst():
    cgst, sgst = cli.split_tax(Decimal("100.01"))
    assert cgst + sgst == Decimal("100.01")
    assert sgst >= cgst


def test_zero_rate():
    base, tax, total = cli.add_gst(500, 0)
    assert tax == Decimal("0.00")
    assert total == Decimal("500.00")


def test_fractional_rate():
    _base, tax, _total = cli.add_gst(1000, 0.25)
    assert tax == Decimal("2.50")


def test_quiet_prints_only_the_total(capsys):
    assert cli.main(["1000", "--rate", "18", "--quiet"]) == 0
    assert capsys.readouterr().out.strip() == "1180.00"


def test_main_prints_the_breakdown(capsys):
    assert cli.main(["1180", "--rate", "18", "--mode", "remove", "--split"]) == 0
    out = capsys.readouterr().out
    assert "base" in out and "cgst" in out and "sgst" in out


def test_negative_amount_is_rejected(capsys):
    assert cli.main(["-5"]) == 2
    assert "gstcalc:" in capsys.readouterr().err


# --- regression tests for DT-20261215-029 and -030 --------------------------

def test_nan_amount_is_rejected(capsys):
    assert cli.main(["nan"]) == 2
    assert "finite" in capsys.readouterr().err


def test_infinite_amount_is_rejected(capsys):
    """Used to raise decimal.InvalidOperation with a traceback."""
    assert cli.main(["inf", "--rate", "18"]) == 2
    assert "finite" in capsys.readouterr().err


def test_infinite_rate_is_rejected():
    assert cli.main(["1000", "--rate", "inf"]) == 2
