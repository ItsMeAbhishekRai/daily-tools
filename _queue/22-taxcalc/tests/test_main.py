import json
import sys

import pytest

import taxcalc_main as cli


def run(*argv):
    return cli.main(list(argv))


def report(income, deductions=0, salaried=False, slabs=None):
    slabs = slabs or cli.validate_slabs(cli.DEFAULT_SLABS)
    return cli.compare(income, deductions, salaried, slabs)


# --- slab arithmetic --------------------------------------------------------

def test_slab_tax_basic_old_regime():
    slabs = cli.DEFAULT_SLABS["regimes"]["old"]["slabs"]
    assert cli.slab_tax(250000, slabs) == 0
    assert cli.slab_tax(500000, slabs) == pytest.approx(12500)
    assert cli.slab_tax(1000000, slabs) == pytest.approx(112500)
    assert cli.slab_tax(1450000, slabs) == pytest.approx(247500)


def test_slab_tax_basic_new_regime():
    slabs = cli.DEFAULT_SLABS["regimes"]["new"]["slabs"]
    assert cli.slab_tax(400000, slabs) == 0
    assert cli.slab_tax(800000, slabs) == pytest.approx(20000)
    assert cli.slab_tax(1200000, slabs) == pytest.approx(60000)
    assert cli.slab_tax(1425000, slabs) == pytest.approx(93750)


def test_slab_tax_zero_income_is_zero():
    slabs = cli.DEFAULT_SLABS["regimes"]["new"]["slabs"]
    assert cli.slab_tax(0, slabs) == 0


# --- rebate 87A -------------------------------------------------------------

def test_old_regime_rebate_clears_tax_up_to_5_lakh():
    out = report(500000)["regimes"]["old"]
    assert out["tax_before_rebate"] == pytest.approx(12500)
    assert out["rebate"] == pytest.approx(12500)
    assert out["total_tax"] == 0


def test_old_regime_rebate_stops_above_5_lakh():
    out = report(500001)["regimes"]["old"]
    assert out["rebate"] == 0
    assert out["tax_after_rebate"] == pytest.approx(12500.20, abs=0.01)


def test_new_regime_rebate_clears_tax_up_to_12_lakh():
    out = report(1200000)["regimes"]["new"]
    assert out["tax_before_rebate"] == pytest.approx(60000)
    assert out["rebate"] == pytest.approx(60000)
    assert out["total_tax"] == 0


def test_new_regime_marginal_relief_just_over_12_lakh():
    out = report(1200001)["regimes"]["new"]
    assert out["tax_after_rebate"] == pytest.approx(1.0, abs=0.01)
    assert out["total_tax"] == pytest.approx(1.04, abs=0.01)


def test_new_regime_marginal_relief_10k_over():
    out = report(1210000)["regimes"]["new"]
    assert out["tax_after_rebate"] == pytest.approx(10000)
    assert out["total_tax"] == pytest.approx(10400)


def test_old_regime_has_no_marginal_relief():
    out = report(510000)["regimes"]["old"]
    # 5% slab + 20% on 10,000 over 5 lakh, no relief.
    assert out["tax_after_rebate"] == pytest.approx(12500 + 2000)


# --- standard deduction and deductions --------------------------------------

def test_salaried_standard_deduction_amounts():
    out = report(1500000, salaried=True)
    assert out["regimes"]["old"]["standard_deduction"] == 50000
    assert out["regimes"]["new"]["standard_deduction"] == 75000


def test_not_salaried_gets_no_standard_deduction():
    out = report(1500000, salaried=False)
    assert out["regimes"]["old"]["standard_deduction"] == 0
    assert out["regimes"]["new"]["standard_deduction"] == 0


def test_standard_deduction_never_exceeds_income():
    out = report(30000, salaried=True)["regimes"]["old"]
    assert out["standard_deduction"] == 30000
    assert out["taxable_income"] == 0
    assert out["total_tax"] == 0


def test_deductions_apply_to_old_regime_only():
    out = report(1500000, deductions=200000, salaried=True)
    old, new = out["regimes"]["old"], out["regimes"]["new"]
    assert old["other_deductions"] == 200000
    assert old["taxable_income"] == 1250000
    assert new["other_deductions"] == 0
    assert new["taxable_income"] == 1425000


def test_deductions_are_capped_at_remaining_income():
    out = report(100000, deductions=500000, salaried=False)["regimes"]["old"]
    assert out["other_deductions"] == 100000
    assert out["taxable_income"] == 0


# --- full bills -------------------------------------------------------------

def test_old_regime_10_lakh_unsalaried():
    out = report(1000000)["regimes"]["old"]
    assert out["taxable_income"] == 1000000
    assert out["tax_after_rebate"] == pytest.approx(112500)
    assert out["cess"] == pytest.approx(4500)
    assert out["total_tax"] == pytest.approx(117000)


def test_new_regime_10_lakh_unsalaried_is_zero_tax():
    out = report(1000000)["regimes"]["new"]
    assert out["tax_before_rebate"] == pytest.approx(40000)
    assert out["total_tax"] == 0


def test_salaried_15_lakh_comparison():
    out = report(1500000, salaried=True)
    assert out["regimes"]["old"]["total_tax"] == pytest.approx(257400)
    assert out["regimes"]["new"]["total_tax"] == pytest.approx(97500)
    assert out["cheaper"] == "new"
    assert out["savings"] == pytest.approx(159900)


def test_salaried_15_lakh_with_2_lakh_deductions():
    out = report(1500000, deductions=200000, salaried=True)
    assert out["regimes"]["old"]["total_tax"] == pytest.approx(195000)
    assert out["regimes"]["new"]["total_tax"] == pytest.approx(97500)
    assert out["savings"] == pytest.approx(97500)


def test_old_regime_can_win_with_large_deductions():
    out = report(2000000, deductions=800000, salaried=True)
    assert out["cheaper"] == "old"
    assert out["savings"] == pytest.approx(28600)
    assert out["regimes"]["old"]["total_tax"] == pytest.approx(163800)
    assert out["regimes"]["new"]["total_tax"] == pytest.approx(192400)


def test_zero_income_is_a_tie():
    out = report(0)
    assert out["cheaper"] == "tie"
    assert out["savings"] == 0
    assert out["regimes"]["new"]["effective_rate"] == 0


# --- surcharge and cess -----------------------------------------------------

def test_old_regime_surcharge_at_51_lakh():
    # 10% of 13,42,500 would be 1,34,250, but marginal relief caps it at 70,000.
    out = report(5100000)["regimes"]["old"]
    assert out["tax_after_rebate"] == pytest.approx(1342500)
    assert out["surcharge"] == pytest.approx(70000)
    assert out["cess"] == pytest.approx(56500)
    assert out["total_tax"] == pytest.approx(1469000)


def test_new_regime_surcharge_at_51_lakh():
    out = report(5100000)["regimes"]["new"]
    assert out["tax_after_rebate"] == pytest.approx(1110000)
    assert out["surcharge"] == pytest.approx(70000)
    assert out["cess"] == pytest.approx(47200)
    assert out["total_tax"] == pytest.approx(1227200)


def test_surcharge_marginal_relief_at_50_lakh_boundary():
    out = report(5000001)["regimes"]["old"]
    # One rupee over 50 lakh must not trigger the full 10% surcharge.
    assert out["tax_after_rebate"] == pytest.approx(1312500.30, abs=0.01)
    assert out["surcharge"] == pytest.approx(0.70, abs=0.01)
    assert out["total_tax"] == pytest.approx(1365001.04, abs=0.02)


def test_new_regime_surcharge_caps_at_25_percent():
    out = report(60000000)["regimes"]["new"]
    assert out["surcharge"] == pytest.approx(17580000 * 0.25)
    assert out["surcharge"] / out["tax_after_rebate"] == pytest.approx(0.25)


def test_old_regime_surcharge_reaches_37_percent():
    out = report(60000000)["regimes"]["old"]
    assert out["surcharge"] / out["tax_after_rebate"] == pytest.approx(0.37)


def test_cess_is_four_percent_of_tax_plus_surcharge():
    out = report(5100000)["regimes"]["old"]
    assert out["cess"] == pytest.approx((out["tax_after_rebate"] + out["surcharge"]) * 0.04)


# --- amount parsing and input validation ------------------------------------

@pytest.mark.parametrize("text,expected", [
    ("1500000", 1500000),
    ("15,00,000", 1500000),
    ("1_500_000", 1500000),
    (" 250000 ", 250000),
    ("0", 0),
    ("12500.50", 12500.5),
])
def test_parse_amount_accepts_common_shapes(text, expected):
    assert cli.parse_amount(text) == pytest.approx(expected)


@pytest.mark.parametrize("text", ["", "abc", "-1", "nan", "inf", "1e15"])
def test_parse_amount_rejects_bad_values(text):
    with pytest.raises(cli.TaxError):
        cli.parse_amount(text)


def test_parse_amount_rejects_boolean_like_text():
    with pytest.raises(cli.TaxError):
        cli.parse_amount("true")


def test_main_rejects_negative_income_with_exit_2(capsys):
    assert run("--income", "-5") == 2
    err = capsys.readouterr().err
    assert err.startswith("taxcalc:")
    assert "negative" in err


def test_main_rejects_non_numeric_income_with_exit_2(capsys):
    assert run("--income", "lots") == 2
    assert "must be a number" in capsys.readouterr().err


def test_main_requires_income(capsys):
    with pytest.raises(SystemExit) as exc:
        run()
    assert exc.value.code == 2


# --- slabs files ------------------------------------------------------------

CUSTOM = {
    "label": "Example slabs (illustrative only)",
    "cess_rate": 0.04,
    "regimes": {
        "old": {
            "slabs": [[500000, 0.0], [None, 0.20]],
            "standard_deduction": 50000,
            "allows_deductions": True,
            "rebate": {"limit": 500000, "max": 12500, "marginal_relief": False},
            "surcharge": [],
            "max_surcharge": 0,
        },
        "new": {
            "slabs": [[600000, 0.0], [None, 0.10]],
            "standard_deduction": 75000,
            "allows_deductions": False,
            "rebate": {"limit": 700000, "max": 10000, "marginal_relief": True},
            "surcharge": [[5000000, 0.10]],
            "max_surcharge": 0.10,
        },
    },
}


def test_validate_slabs_accepts_a_custom_document():
    clean = cli.validate_slabs(CUSTOM)
    assert clean["label"] == "Example slabs (illustrative only)"
    assert clean["regimes"]["new"]["slabs"][0] == [600000, 0.0]


@pytest.mark.parametrize("bad", [
    [],
    {"regimes": {}},
    {"regimes": {"old": CUSTOM["regimes"]["old"]}},
    {"regimes": {"old": {}, "new": CUSTOM["regimes"]["new"]}},
])
def test_validate_slabs_rejects_bad_documents(bad):
    with pytest.raises(cli.TaxError):
        cli.validate_slabs(bad)


def test_validate_slabs_rejects_slabs_without_open_top():
    data = json.loads(json.dumps(CUSTOM))
    data["regimes"]["new"]["slabs"] = [[600000, 0.0], [1200000, 0.10]]
    with pytest.raises(cli.TaxError) as exc:
        cli.validate_slabs(data)
    assert "null" in str(exc.value)


def test_validate_slabs_rejects_decreasing_limits():
    data = json.loads(json.dumps(CUSTOM))
    data["regimes"]["old"]["slabs"] = [[500000, 0.0], [400000, 0.1], [None, 0.2]]
    with pytest.raises(cli.TaxError):
        cli.validate_slabs(data)


def test_validate_slabs_rejects_rate_above_one():
    data = json.loads(json.dumps(CUSTOM))
    data["regimes"]["old"]["slabs"] = [[500000, 0.0], [None, 1.5]]
    with pytest.raises(cli.TaxError):
        cli.validate_slabs(data)


def test_validate_slabs_rejects_decreasing_surcharge_thresholds():
    data = json.loads(json.dumps(CUSTOM))
    data["regimes"]["old"]["surcharge"] = [[10000000, 0.1], [5000000, 0.05]]
    with pytest.raises(cli.TaxError):
        cli.validate_slabs(data)


def test_load_slabs_rejects_missing_file(tmp_path):
    with pytest.raises(cli.TaxError) as exc:
        cli.load_slabs(str(tmp_path / "nope.json"))
    assert "cannot read" in str(exc.value)


def test_load_slabs_rejects_invalid_json(tmp_path):
    path = tmp_path / "slabs.json"
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(cli.TaxError):
        cli.load_slabs(str(path))


def test_load_slabs_rejects_oversized_file(tmp_path):
    path = tmp_path / "slabs.json"
    path.write_bytes(b" " * (cli.MAX_SLABS_BYTES + 10))
    with pytest.raises(cli.TaxError) as exc:
        cli.load_slabs(str(path))
    assert "larger" in str(exc.value)


def test_custom_slabs_end_to_end(tmp_path, capsys):
    path = tmp_path / "slabs.json"
    path.write_text(json.dumps(CUSTOM), encoding="utf-8")
    assert run("--income", "1500000", "--salaried", "--slabs", str(path), "--json") == 0
    data = json.loads(capsys.readouterr().out)
    assert data["slabs_label"] == "Example slabs (illustrative only)"
    # Old: taxable 14,50,000 -> 20% over 5 lakh = 1,90,000, cess 7,600.
    assert data["regimes"]["old"]["total_tax"] == pytest.approx(197600)
    # New: taxable 14,25,000 -> 10% over 6 lakh = 82,500, cess 3,300.
    assert data["regimes"]["new"]["total_tax"] == pytest.approx(85800)
    assert data["cheaper"] == "new"


# --- output formatting ------------------------------------------------------

@pytest.mark.parametrize("value,expected", [
    (0, "0"),
    (999, "999"),
    (1000, "1,000"),
    (100000, "1,00,000"),
    (1500000, "15,00,000"),
    (12345678, "1,23,45,678"),
    (-1500000, "-15,00,000"),
    (12500.5, "12,500.50"),
])
def test_format_inr_uses_indian_grouping(value, expected):
    assert cli.format_inr(value, 2 if "." in expected else 0) == expected


def test_text_output_has_table_and_verdict(capsys):
    assert run("--income", "1500000", "--salaried") == 0
    out = capsys.readouterr().out
    assert "Old regime" in out and "New regime" in out
    assert "New regime is cheaper by Rs 1,59,900" in out
    assert "not tax advice" in out
    assert "FY 2025-26" in out


def test_json_output_shape(capsys):
    assert run("--income", "1500000", "--salaried", "--deductions", "200000", "--json") == 0
    data = json.loads(capsys.readouterr().out)
    assert data["income"] == 1500000
    assert data["salaried"] is True
    assert data["deductions_claimed"] == 200000
    assert data["cheaper"] == "new"
    assert set(data["regimes"]) == {"old", "new"}
    for key in ("taxable_income", "rebate", "surcharge", "cess", "total_tax",
                "effective_rate", "monthly_tax"):
        assert key in data["regimes"]["new"]


def test_monthly_tax_is_annual_over_12(capsys):
    assert run("--income", "1500000", "--salaried", "--json") == 0
    data = json.loads(capsys.readouterr().out)
    new = data["regimes"]["new"]
    assert new["monthly_tax"] == pytest.approx(new["total_tax"] / 12, abs=0.01)


def test_version_and_help(capsys):
    with pytest.raises(SystemExit) as exc:
        run("--version")
    assert exc.value.code == 0
    assert "taxcalc" in capsys.readouterr().out
    with pytest.raises(SystemExit) as exc:
        run("--help")
    assert exc.value.code == 0
    assert "--income" in capsys.readouterr().out
