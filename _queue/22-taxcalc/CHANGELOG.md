# Changelog

All notable changes to taxcalc are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## Unreleased

Nothing yet.

## [0.1.0] - 2026-12-26

### Added

- Old vs new regime side by side: taxable income, rebate 87A, surcharge, cess, total tax and effective rate
- FY 2025-26 (AY 2026-27) slab data built in, and `--slabs FILE` to load any other year's rates from JSON
- Salaried standard deduction (Rs 50,000 old / Rs 75,000 new) with `--salaried`
- Section 87A rebate and marginal relief, plus surcharge marginal relief at each threshold
- Indian digit grouping (15,00,000) and `--json` for scripts
- Pure arithmetic: no network, no files written, standard library only
