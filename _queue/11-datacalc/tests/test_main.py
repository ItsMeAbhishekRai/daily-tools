import pytest

import datacalc_main as cli


def test_daily_allowance_splits_the_plan():
    assert cli.daily_allowance(1.5, 30) == pytest.approx(50.0)


def test_zero_days_is_rejected():
    with pytest.raises(ValueError):
        cli.daily_allowance(1.5, 0)


def test_negative_plan_is_rejected():
    with pytest.raises(ValueError):
        cli.daily_allowance(-1, 30)


def test_hours_for_hd_video():
    assert cli.hours_for(1500, 1500) == pytest.approx(1.0)


def test_hours_for_rejects_zero_rate():
    with pytest.raises(ValueError):
        cli.hours_for(100, 0)


def test_table_covers_every_activity():
    rows = cli.table(1000)
    assert set(rows) == set(cli.ACTIVITIES)
    assert rows["hd"] > rows["video4k"]


def test_custom_rate():
    assert cli.table(2000, mb_per_hour=500) == {"custom": pytest.approx(4.0)}


def test_render_shows_the_allowance():
    text = cli.render(1.5, 30, 50.0, {"hd": 0.03})
    assert "50 MB" in text
    assert "HD video" in text


def test_main_prints_the_table(capsys):
    assert cli.main(["--plan", "1.5", "--days", "30"]) == 0
    out = capsys.readouterr().out
    assert "per day" in out and "hours" in out


def test_main_list(capsys):
    assert cli.main(["--plan", "1", "--list"]) == 0
    assert "MB/hour" in capsys.readouterr().out


def test_main_rejects_zero_days(capsys):
    assert cli.main(["--plan", "1", "--days", "0"]) == 2


# --- regression test for DT-20261215-049 ------------------------------------

def test_nan_plan_is_rejected(capsys):
    assert cli.main(["--plan", "nan"]) == 2
    assert "finite" in capsys.readouterr().err
