# Changelog

## 0.1.0 - 2026-12-01

- Parse Net / N, 2/10 Net 30, Due on receipt and cash abbreviations, EOM, Net n EOM, and proximo terms.
- Calendar-day due and discount dates; month-end and proximo dates that do not exist are clamped.
- `date` and `csv` commands, `--format json`.
- Zero runtime dependencies. Tests and example outputs are checked on Python 3.10-3.13.
