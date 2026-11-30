> **Need due dates from a column of payment terms such as Net 30 or 2/10 Net 30? Start here.**
> pay-terms parses those phrases, plus cash-on-delivery, end-of-month and proximo forms, and computes the due date and any discount date from an invoice date. It uses calendar days, not bank days.

<div align="center">

# pay-terms

**What date is this invoice actually due?**

[![CI](https://github.com/purkat0301-sys/pay-terms/actions/workflows/ci.yml/badge.svg)](https://github.com/purkat0301-sys/pay-terms/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB.svg)](pyproject.toml)
[![Dependencies: 0](https://img.shields.io/badge/dependencies-0-brightgreen.svg)](pyproject.toml)

<img src="docs/csv.svg" alt="pay-terms csv listing due dates for Net 30, 2/10 Net 30, EOM, 10th prox and Due on receipt, and flagging an unparsed phrase" width="900">

<sub>Real output on the fictional file in <a href="examples">examples/</a>. Made with <a href="https://github.com/purkat0301-sys/readme-shots">readme-shots</a>.</sub>

</div>

---

## Why

Invoice CSVs often carry a free-text terms column. A person can read `2/10 Net 30`; a spreadsheet usually cannot, so ageing and cash forecasts go wrong. pay-terms turns the phrase into dates you can sort on.

## Quick start

```bash
pip install git+https://github.com/purkat0301-sys/pay-terms

pay-terms date 2026-01-15 "Net 30"
pay-terms date 2026-03-01 "2/10 Net 30"
pay-terms csv invoices.csv
```

## What it parses

| Phrase | Result (from the invoice date) |
|---|---|
| `Net 30`, `N30`, `30 days` | Due in that many **calendar** days |
| `2/10 Net 30` (and `1.5/10 Net 30`) | Discount date in 10 days at 2% (or 1.5%), due in 30 days |
| `Due on receipt`, `COD`, `CIA`, `CBD`, `CWO`, `PIA` | Due on the invoice date |
| `EOM` | Due on the last day of the invoice month |
| `Net 10 EOM` | Due 10 calendar days after that month end |
| `2/10 EOM` | Discount and due 10 days after month end, at 2% |
| `10th prox`, `31 prox` | That day of the **following** month; a date that does not exist (31 February) is clamped to the last day of that month |

Unrecognised phrases are reported as `unparsed` and fail the run. Dates are `YYYY-MM-DD`. Exit codes: `0` all parsed, `1` unparsed or bad dates, `2` usage or read error.

## Use it in CI

```yaml
- run: pip install git+https://github.com/purkat0301-sys/pay-terms
- run: pay-terms csv invoices.csv
```

## Limitations

- Days are calendar days, not business days, and there is no holiday calendar in 0.1.0.
- `2/10 EOM` is treated as a short form whose due date is also EOM+10. If your contracts use a different net date, say so in an issue.
- Free-text clauses such as "as agreed" are not guessed at; they fail on purpose.
- This is not legal advice about when a debt is due. Tested on made-up invoices.

## Compared with other options

ERP systems compute due dates inside their own ledgers. A GitHub search on 2026-12-01 found no small, dependency-free CLI with this mix of Net, EOM and proximo forms. Related: [ar-aging](https://github.com/purkat0301-sys/ar-aging).

## Develop

```bash
python -m pip install -r requirements-dev.txt -e .
python -m pytest
```

Dependencies are pinned in `requirements-dev.txt`, and the workflow actions are pinned to commit SHAs. Plan: [ROADMAP.md](ROADMAP.md). Changes: [CHANGELOG.md](CHANGELOG.md). How it was checked: [docs/EVAL.md](docs/EVAL.md).

## License

MIT, see [LICENSE](LICENSE).
