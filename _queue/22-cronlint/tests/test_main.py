"""Tests for cronlint. Run with `pytest -q` from the tool folder."""
import io
import json
from datetime import datetime

import pytest

import cronlint_main as cli

AT = datetime(2026, 12, 17, 9, 36)  # a Thursday, after the 02:30 slot has passed


# --- field parsing ---------------------------------------------------------

def test_star_covers_the_whole_field():
    values, star = cli.parse_field("*", "minute", 0, 59)
    assert values == frozenset(range(60))
    assert star is True


def test_list_and_range():
    values, star = cli.parse_field("0,30", "minute", 0, 59)
    assert values == {0, 30}
    values, _ = cli.parse_field("9-11", "hour", 0, 23)
    assert values == {9, 10, 11}
    assert star is False


def test_step_over_a_range_and_from_a_start():
    values, _ = cli.parse_field("*/15", "minute", 0, 59)
    assert values == {0, 15, 30, 45}
    values, _ = cli.parse_field("5/20", "minute", 0, 59)
    assert values == {5, 25, 45}
    values, _ = cli.parse_field("9-17/4", "hour", 0, 23)
    assert values == {9, 13, 17}


def test_month_and_weekday_names():
    values, _ = cli.parse_field("JAN-MAR", "month", 1, 12, cli.MONTHS)
    assert values == {1, 2, 3}
    values, _ = cli.parse_field("mon-fri", "day of week", 0, 7, cli.DAYS)
    assert values == {1, 2, 3, 4, 5}


def test_names_mixed_with_numbers():
    values, _ = cli.parse_field("sun,3", "day of week", 0, 7, cli.DAYS)
    assert values == {0, 3}


def test_out_of_range_is_an_error():
    with pytest.raises(cli.CronError):
        cli.parse_field("60", "minute", 0, 59)
    with pytest.raises(cli.CronError):
        cli.parse_field("0", "day of month", 1, 31)


def test_reversed_range_is_an_error():
    with pytest.raises(cli.CronError) as caught:
        cli.parse_field("22-2", "hour", 0, 23)
    assert "backwards" in str(caught.value)


def test_bad_step_is_an_error():
    for text in ("*/0", "*/x", "*/"):
        with pytest.raises(cli.CronError):
            cli.parse_field(text, "minute", 0, 59)


def test_garbage_is_an_error():
    with pytest.raises(cli.CronError):
        cli.parse_field("banana", "minute", 0, 59)
    with pytest.raises(cli.CronError):
        cli.parse_field("1,,2", "minute", 0, 59)


def test_schedule_needs_exactly_five_fields():
    with pytest.raises(cli.CronError):
        cli.parse_schedule("0 0 * *")
    with pytest.raises(cli.CronError):
        cli.parse_schedule("0 0 * * * *")


def test_sunday_can_be_written_as_seven():
    assert cli.parse_schedule("0 0 * * 7").weekdays == {0}
    assert cli.parse_schedule("0 0 * * 0").weekdays == {0}
    assert cli.parse_schedule("0 0 * * SUN").weekdays == {0}


# --- explaining ------------------------------------------------------------

def test_explain_a_daily_job():
    assert cli.explain(cli.parse_schedule("30 2 * * *")) == "at 02:30, every day"


def test_explain_every_minute():
    assert cli.explain(cli.parse_schedule("* * * * *")) == "every minute, every day"


def test_explain_business_hours():
    text = cli.explain(cli.parse_schedule("*/15 9-17 * * 1-5"))
    assert text == "at minutes 0, 15, 30, 45 past hours 9-17, on Mon-Fri"


def test_explain_month_and_day_of_month():
    text = cli.explain(cli.parse_schedule("0 0 1 1 *"))
    assert text == "at 00:00, on day 1 of the month, in January"


def test_compact_collapses_runs_of_numbers():
    assert cli._compact([9, 10, 11, 17]) == "9-11, 17"
    assert cli._compact([0, 15, 30, 45]) == "0, 15, 30, 45"
    assert cli._compact([]) == ""


def test_explain_says_when_cron_uses_or():
    text = cli.explain(cli.parse_schedule("0 4 1 * 1"))
    assert "cron uses OR" in text


# --- next runs -------------------------------------------------------------

def test_next_runs_skips_a_slot_that_has_passed():
    schedule = cli.parse_schedule("30 2 * * *")
    runs = cli.next_runs(schedule, AT, 2)
    assert [run.isoformat(sep=" ", timespec="minutes") for run in runs] == [
        "2026-12-18 02:30", "2026-12-19 02:30"]


def test_next_runs_includes_today_when_it_is_still_ahead():
    schedule = cli.parse_schedule("30 2 * * *")
    runs = cli.next_runs(schedule, datetime(2026, 12, 17, 1, 0), 1)
    assert runs[0].isoformat(sep=" ", timespec="minutes") == "2026-12-17 02:30"


def test_next_runs_or_semantics_between_dom_and_dow():
    schedule = cli.parse_schedule("0 0 1 * 1")
    runs = cli.next_runs(schedule, AT, 3)
    assert [run.isoformat(sep=" ", timespec="minutes") for run in runs] == [
        "2026-12-21 00:00", "2026-12-28 00:00", "2027-01-01 00:00"]


def test_next_runs_zero_count_is_empty():
    assert cli.next_runs(cli.parse_schedule("0 0 * * *"), AT, 0) == []


def test_a_february_30th_job_never_runs():
    schedule = cli.parse_schedule("0 0 30 2 *")
    assert cli.next_runs(schedule, AT, 1) == []


def test_matches_uses_or_for_both_day_fields():
    schedule = cli.parse_schedule("0 4 1 * 1")
    assert cli.matches(schedule, datetime(2026, 12, 21, 4, 0))   # a Monday
    assert cli.matches(schedule, datetime(2027, 1, 1, 4, 0))     # the first
    assert not cli.matches(schedule, datetime(2026, 12, 22, 4, 0))  # a Tuesday


# --- line analysis ---------------------------------------------------------

def test_comments_and_blanks_are_skipped():
    assert cli.analyse_line(1, "", at=AT)["kind"] == "comment"
    assert cli.analyse_line(2, "# backup", at=AT)["kind"] == "comment"


def test_environment_lines_are_recognised():
    info = cli.analyse_line(3, "MAILTO=ops@example.com", at=AT)
    assert info["kind"] == "environment"
    assert info["error"] is None


def test_macro_daily_behaves_like_its_five_fields():
    info = cli.analyse_line(4, "@daily /usr/local/bin/backup", at=AT)
    assert info["kind"] == "macro"
    assert info["explanation"] == "at 00:00, every day"
    assert info["next"][0] == "2026-12-18 00:00"


def test_reboot_has_no_schedule():
    info = cli.analyse_line(5, "@reboot /usr/local/bin/warm", at=AT)
    assert info["error"] is None
    assert info["next"] == []
    assert "daemon starts" in info["explanation"]


def test_unknown_macro_is_an_error():
    info = cli.analyse_line(6, "@fortnightly /bin/true", at=AT)
    assert "unknown macro" in info["error"]


def test_macro_without_a_command_is_an_error():
    assert cli.analyse_line(7, "@daily", at=AT)["error"]


def test_unescaped_percent_is_a_warning():
    info = cli.analyse_line(8, "0 3 * * * /bin/rotate a%b", at=AT)
    assert any("%" in warning for warning in info["warnings"])


def test_escaped_percent_is_not_a_warning():
    info = cli.analyse_line(9, "0 3 * * * /bin/rotate a\\%b", at=AT)
    assert info["warnings"] == []


def test_step_of_one_is_a_warning():
    info = cli.analyse_line(10, "0 0 */1 * * /bin/true", at=AT)
    assert any("step of 1" in warning for warning in info["warnings"])


def test_user_column_is_parsed_when_asked():
    info = cli.analyse_line(11, "30 2 * * * root /usr/local/bin/backup",
                            user_column=True, at=AT)
    assert info["error"] is None
    assert info["user"] == "root"
    assert info["command"] == "/usr/local/bin/backup"


# --- command line ----------------------------------------------------------

def test_clean_file_exits_zero(tmp_path, capsys):
    path = tmp_path / "crontab"
    path.write_text("30 2 * * * /bin/true\n", encoding="utf-8")
    assert cli.main([str(path), "--at", "2026-12-17T09:36"]) == 0
    out = capsys.readouterr().out
    assert "at 02:30, every day" in out
    assert "next: 2026-12-18 02:30" in out


def test_warning_exits_one(tmp_path, capsys):
    path = tmp_path / "crontab"
    path.write_text("0 4 1 * 1 /bin/report\n", encoding="utf-8")
    assert cli.main([str(path), "--at", "2026-12-17T09:36"]) == 1
    assert "warning:" in capsys.readouterr().out


def test_error_exits_one(tmp_path, capsys):
    path = tmp_path / "crontab"
    path.write_text("bad 2 * * * /bin/nope\n", encoding="utf-8")
    assert cli.main([str(path), "--at", "2026-12-17T09:36"]) == 1
    assert "minute: 'bad' is not a number" in capsys.readouterr().out


def test_never_running_line_is_reported(tmp_path, capsys):
    path = tmp_path / "crontab"
    path.write_text("0 0 31 2 * /bin/echo\n", encoding="utf-8")
    assert cli.main([str(path), "--at", "2026-12-17T09:36"]) == 1
    assert "never runs" in capsys.readouterr().out


def test_duplicate_lines_are_flagged(tmp_path, capsys):
    path = tmp_path / "crontab"
    path.write_text("0 3 * * * /bin/job\n0 3 * * * /bin/job\n", encoding="utf-8")
    assert cli.main([str(path), "--at", "2026-12-17T09:36"]) == 1
    assert "same schedule and command as line 1" in capsys.readouterr().out


def test_quiet_prints_only_problems(tmp_path, capsys):
    path = tmp_path / "crontab"
    path.write_text("0 3 * * * /bin/fine\nbad 3 * * * /bin/broken\n", encoding="utf-8")
    assert cli.main([str(path), "--at", "2026-12-17T09:36", "--quiet"]) == 1
    out = capsys.readouterr().out
    assert "/bin/fine" not in out
    assert "/bin/broken" in out


def test_json_output_is_machine_readable(tmp_path, capsys):
    path = tmp_path / "crontab"
    path.write_text("30 2 * * * /bin/true\n", encoding="utf-8")
    assert cli.main([str(path), "--at", "2026-12-17T09:36", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["summary"] == {"lines": 1, "ok": 1, "warnings": 0, "errors": 0}
    assert payload["lines"][0]["next"] == ["2026-12-18 02:30", "2026-12-19 02:30"]


def test_missing_file_exits_two(tmp_path, capsys):
    assert cli.main([str(tmp_path / "nope")]) == 2
    assert "cannot read" in capsys.readouterr().err


def test_a_directory_is_not_a_crontab(tmp_path, capsys):
    assert cli.main([str(tmp_path)]) == 2
    assert "not a regular file" in capsys.readouterr().err


def test_bad_reference_time_exits_two(tmp_path, capsys):
    path = tmp_path / "crontab"
    path.write_text("0 3 * * * /bin/true\n", encoding="utf-8")
    assert cli.main([str(path), "--at", "yesterday"]) == 2
    assert "ISO 8601" in capsys.readouterr().err


def test_bad_next_exits_two(tmp_path, capsys):
    path = tmp_path / "crontab"
    path.write_text("0 3 * * * /bin/true\n", encoding="utf-8")
    assert cli.main([str(path), "--next", "-1"]) == 2
    assert cli.main([str(path), "--next", str(cli.MAX_NEXT + 1)]) == 2
    assert "--next must be" in capsys.readouterr().err


def test_stdin_is_read_when_no_file_is_given(monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", io.StringIO("0 3 * * * /bin/true\n"))
    assert cli.main(["--at", "2026-12-17T09:36"]) == 0
    assert "at 03:00, every day" in capsys.readouterr().out


def test_oversized_input_is_refused(tmp_path, capsys):
    path = tmp_path / "huge"
    path.write_bytes(b"#" * (cli.MAX_BYTES + 1))
    assert cli.main([str(path)]) == 2
    assert "larger than" in capsys.readouterr().err
