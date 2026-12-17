# Changelog

All notable changes to cronlint are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## Unreleased

Nothing yet.

## [0.1.0] - 2026-12-15

### Added

- Validates all five fields: `*`, lists, ranges, steps, `JAN`/`MON` names, and 7 as Sunday
- Explains each line in plain English: `at 02:30, every day`, `at minutes 0, 15, 30, 45 past hours 9-17, on Mon-Fri`
- Computes the next run times from a reference instant you choose, so the output is reproducible
- Catches schedules that can never fire, like 31 February, before the job silently does nothing
- Warns when day-of-month and day-of-week are both set, because cron ORs them rather than ANDs
- Warns about an un-escaped `%` in a command, which cron turns into a newline
- Understands `@daily`, `@hourly`, `@weekly`, `@monthly`, `@yearly`, `@midnight` and `@reboot`
- Flags duplicate lines and pointless steps like `*/1`
- `--user-column` for `/etc/crontab` style files, `--json` for scripting, `--quiet` for problems only
- Exit code 1 when anything is wrong, so it drops straight into CI or a pre-deploy hook
