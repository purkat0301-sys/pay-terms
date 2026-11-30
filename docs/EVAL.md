# How pay-terms was checked

The dates are ordinary calendar arithmetic, re-checked in the unit tests with known examples:

- 15 January 2026 + Net 30 = 14 February 2026; 31 January 2026 + 30 calendar days = 2 March 2026.
- `2/10 Net 30` from 1 March 2026: discount 11 March, due 31 March.
- `EOM` from 15 January = 31 January; `Net 10 EOM` = 10 February; `10th prox` from 20 January = 10 February; `31 prox` from 20 January 2026 = 28 February (not a leap year).
- Unparsed phrases fail; a non-ISO date fails with exit 2.

The example CSVs are replayed in CI. 13 tests on Python 3.10-3.13. This is not a test against a live AR extract.
