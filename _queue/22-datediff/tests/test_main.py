import io
import json
import subprocess
import sys

import pytest

import datediff_main as cli


def run(capsys, argv):
    code = cli.main(argv)
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def write(tmp_path, name, text):
    target = tmp_path / name
    target.write_text(text, encoding="utf-8")
    return target


# --- calendar day counts ----------------------------------------------------

def test_plain_span_excludes_end_date(capsys):
    code, out, err = run(capsys, ["2026-12-01", "2026-12-31"])
    assert code == 0
    assert err == ""
    assert "2026-12-01 -> 2026-12-31 (end date not counted)" in out
    assert "calendar days   30" in out


def test_inclusive_counts_both_ends(capsys):
    code, out, _ = run(capsys, ["2026-12-01", "2026-12-31", "--inclusive"])
    assert code == 0
    assert "(both dates counted)" in out
    assert "calendar days   31" in out


def test_same_day_exclusive_is_zero(capsys):
    code, out, _ = run(capsys, ["2026-12-24", "2026-12-24"])
    assert code == 0
    assert "calendar days   0" in out
    assert "working days    0" in out


def test_same_day_inclusive_is_one(capsys):
    code, out, _ = run(capsys, ["2026-12-24", "2026-12-24", "--inclusive"])
    assert code == 0
    assert "calendar days   1" in out


def test_leap_february(capsys):
    code, out, _ = run(capsys, ["2024-02-01", "2024-03-01"])
    assert code == 0
    assert "calendar days   29" in out


def test_weeks_are_rounded(capsys):
    code, out, _ = run(capsys, ["2026-12-01", "2026-12-31"])
    assert code == 0
    assert "weeks           4.29" in out


# --- weekends ---------------------------------------------------------------

def test_default_weekend_is_sat_sun(capsys):
    # December 2026: 1st is a Tuesday, so 31 days exclusive end = 30 days.
    code, out, _ = run(capsys, ["2026-12-01", "2026-12-31"])
    assert code == 0
    assert "weekend days    8" in out
    assert "weekdays        22" in out
    assert "working days    22" in out
    assert "(days off: sat, sun)" in out


def test_custom_weekend_fri_sat(capsys):
    code, out, _ = run(capsys, ["2026-01-01", "2026-01-31", "--inclusive", "--weekend", "fri,sat"])
    assert code == 0
    assert "(days off: fri, sat)" in out
    assert "calendar days   31" in out
    assert "weekend days    10" in out
    assert "working days    21" in out


def test_weekend_none_counts_every_day(capsys):
    code, out, _ = run(capsys, ["2026-12-01", "2026-12-31", "--weekend", "none"])
    assert code == 0
    assert "weekend days    0" in out
    assert "working days    30" in out
    assert "(days off: none)" in out


def test_weekend_names_are_case_insensitive(capsys):
    code, out, _ = run(capsys, ["2026-12-01", "2026-12-31", "--weekend", "SAT, SUN"])
    assert code == 0
    assert "(days off: sat, sun)" in out


def test_all_days_off_gives_zero_working_days(capsys):
    code, out, _ = run(
        capsys,
        ["2026-12-01", "2026-12-02", "--weekend", "mon,tue,wed,thu,fri,sat,sun"],
    )
    assert code == 0
    assert "working days    0" in out


# --- holidays ---------------------------------------------------------------

def test_holidays_on_weekdays_reduce_working_days(tmp_path, capsys):
    holidays = write(tmp_path, "holidays.txt", "2026-12-25\n2026-12-26\n")
    code, out, _ = run(
        capsys, ["2026-12-01", "2026-12-31", "--holidays", str(holidays)])
    assert code == 0
    # 2026-12-25 is a Friday (working day), 2026-12-26 is a Saturday (already off).
    assert "holidays        1  (2026-12-25)" in out
    assert "working days    21" in out


def test_holiday_comments_and_blank_lines(tmp_path, capsys):
    holidays = write(
        tmp_path,
        "holidays.txt",
        "# Indian holidays 2026\n\n2026-01-26  # Republic Day\n2026-03-04 # Holi\n",
    )
    code, out, _ = run(
        capsys,
        ["2026-01-01", "2026-03-31", "--inclusive", "--holidays", str(holidays)],
    )
    assert code == 0
    assert "holidays        2  (2026-01-26, 2026-03-04)" in out


def test_duplicate_holidays_counted_once(tmp_path, capsys):
    holidays = write(tmp_path, "holidays.txt", "2026-12-25\n2026-12-25\n2026-12-25\n")
    code, out, _ = run(capsys, ["2026-12-01", "2026-12-31", "--holidays", str(holidays)])
    assert code == 0
    assert "holidays        1  (2026-12-25)" in out


def test_holidays_outside_range_are_ignored(tmp_path, capsys):
    holidays = write(tmp_path, "holidays.txt", "2020-01-01\n2030-01-01\n")
    code, out, _ = run(capsys, ["2026-12-01", "2026-12-31", "--holidays", str(holidays)])
    assert code == 0
    assert "holidays        0" in out
    assert "working days    22" in out


def test_utf8_bom_holiday_file_is_accepted(tmp_path, capsys):
    target = tmp_path / "holidays.txt"
    target.write_bytes("\ufeff2026-12-25\n".encode("utf-8"))
    code, out, _ = run(capsys, ["2026-12-01", "2026-12-31", "--holidays", str(target)])
    assert code == 0
    assert "holidays        1" in out


def test_many_holidays_are_truncated_in_text_report(tmp_path, capsys):
    lines = ["2026-{0:02d}-{1:02d}".format(month, day)
             for month in range(1, 13) for day in range(1, 29)]
    holidays = write(tmp_path, "holidays.txt", "\n".join(lines) + "\n")
    code, out, _ = run(capsys, ["2026-01-01", "2026-12-31", "--holidays", str(holidays)])
    assert code == 0
    assert "more" in out
    assert len(out.splitlines()) < 20


# --- JSON output ------------------------------------------------------------

def test_json_output_has_every_field(tmp_path, capsys):
    holidays = write(tmp_path, "holidays.txt", "2026-12-25\n")
    code, out, err = run(
        capsys,
        ["2026-12-01", "2026-12-31", "--holidays", str(holidays), "--json"],
    )
    assert code == 0
    assert err == ""
    data = json.loads(out)
    assert data["start"] == "2026-12-01"
    assert data["end"] == "2026-12-31"
    assert data["inclusive"] is False
    assert data["calendar_days"] == 30
    assert data["weekend_days"] == 8
    assert data["weekdays"] == 22
    assert data["holidays"] == 1
    assert data["holiday_dates"] == ["2026-12-25"]
    assert data["working_days"] == 21


def test_json_inclusive_flag_is_reported(capsys):
    code, out, _ = run(capsys, ["2026-12-24", "2026-12-24", "--inclusive", "--json"])
    assert code == 0
    data = json.loads(out)
    assert data["inclusive"] is True
    assert data["calendar_days"] == 1


# --- bad input --------------------------------------------------------------

@pytest.mark.parametrize("argv", [
    ["2026-13-01", "2026-12-31"],
    ["2026-12-01", "2026-12-32"],
    ["20261201", "2026-12-31"],
    ["01-12-2026", "2026-12-31"],
    ["yesterday", "today"],
    ["2026-02-30", "2026-03-01"],
])
def test_bad_dates_exit_two(capsys, argv):
    code, out, err = run(capsys, argv)
    assert code == 2
    assert out == ""
    assert err.startswith("datediff: ")


def test_end_before_start_is_refused(capsys):
    code, out, err = run(capsys, ["2026-12-31", "2026-12-01"])
    assert code == 2
    assert "before start date" in err


def test_unknown_weekday_is_refused(capsys):
    code, out, err = run(capsys, ["2026-12-01", "2026-12-31", "--weekend", "funday"])
    assert code == 2
    assert "unknown weekday" in err


def test_weekend_none_mixed_with_days_is_refused(capsys):
    code, out, err = run(capsys, ["2026-12-01", "2026-12-31", "--weekend", "none,sat"])
    assert code == 2
    assert "cannot be combined" in err


def test_empty_weekend_is_refused(capsys):
    code, out, err = run(capsys, ["2026-12-01", "2026-12-31", "--weekend", " , "])
    assert code == 2
    assert "--weekend needs day names" in err


def test_missing_holidays_file_is_refused(tmp_path, capsys):
    code, out, err = run(
        capsys, ["2026-12-01", "2026-12-31", "--holidays", str(tmp_path / "nope.txt")])
    assert code == 2
    assert "cannot read holidays file" in err


def test_holidays_directory_is_refused(tmp_path, capsys):
    code, out, err = run(
        capsys, ["2026-12-01", "2026-12-31", "--holidays", str(tmp_path)])
    assert code == 2
    assert "cannot read holidays file" in err


def test_bad_holiday_line_reports_the_line_number(tmp_path, capsys):
    holidays = write(tmp_path, "holidays.txt", "# header\n2026-12-25\nnot-a-date\n")
    code, out, err = run(capsys, ["2026-12-01", "2026-12-31", "--holidays", str(holidays)])
    assert code == 2
    assert "line 3" in err


def test_non_utf8_holiday_file_is_refused(tmp_path, capsys):
    target = tmp_path / "holidays.txt"
    target.write_bytes(b"\xff\xfe2026-12-25\n")
    code, out, err = run(capsys, ["2026-12-01", "2026-12-31", "--holidays", str(target)])
    assert code == 2
    assert "not valid UTF-8" in err


def test_oversized_holiday_file_is_refused(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(cli, "MAX_HOLIDAY_BYTES", 32)
    holidays = write(tmp_path, "holidays.txt", "2026-12-25\n" * 10)
    code, out, err = run(capsys, ["2026-12-01", "2026-12-31", "--holidays", str(holidays)])
    assert code == 2
    assert "larger than" in err


def test_too_many_holidays_is_refused(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(cli, "MAX_HOLIDAYS", 2)
    holidays = write(tmp_path, "holidays.txt", "2026-12-25\n2026-12-26\n2026-12-27\n")
    code, out, err = run(capsys, ["2026-12-01", "2026-12-31", "--holidays", str(holidays)])
    assert code == 2
    assert "more than 2 entries" in err


def test_span_over_limit_is_refused(capsys):
    code, out, err = run(capsys, ["0001-01-01", "9999-12-31"])
    assert code == 2
    assert "limit is 73050 days" in err


def test_missing_arguments_exit_two():
    with pytest.raises(SystemExit) as info:
        cli.main(["2026-12-01"])
    assert info.value.code == 2


def test_help_exits_zero():
    with pytest.raises(SystemExit) as info:
        cli.main(["--help"])
    assert info.value.code == 0


# --- the installed entry point ---------------------------------------------

def test_main_shim_runs_as_a_script():
    result = subprocess.run(
        [sys.executable, "src/main.py", "2026-12-01", "2026-12-31"],
        capture_output=True, text=True, timeout=60,
        cwd=str(__import__("pathlib").Path(__file__).resolve().parent.parent),
    )
    assert result.returncode == 0
    assert "calendar days   30" in result.stdout
