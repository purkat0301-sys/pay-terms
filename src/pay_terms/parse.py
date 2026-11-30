"""Parse payment terms and compute due and discount dates.

Calendar days, not bank days. End-of-month and proximo dates that do not exist
(for example 31 February) land on the last day of that month.
"""
from __future__ import annotations

import calendar
import re
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Optional

# Normalise punctuation and case before matching.
_SPACE = re.compile(r"\s+")
_ALIASES = {
    "DUE ON RECEIPT": "RECEIPT",
    "DUE UPON RECEIPT": "RECEIPT",
    "UPON RECEIPT": "RECEIPT",
    "DUE AT SIGHT": "RECEIPT",
    "CASH ON DELIVERY": "COD",
    "CASH IN ADVANCE": "CIA",
    "CASH BEFORE DELIVERY": "CBD",
    "CASH WITH ORDER": "CWO",
    "PAYMENT IN ADVANCE": "PIA",
    "END OF MONTH": "EOM",
    "END OF THE MONTH": "EOM",
    "PROXIMO": "PROX",
    "PROX.": "PROX",
}


@dataclass(frozen=True)
class Terms:
    raw: str
    kind: str  # net, receipt, eom, prox, cash, unknown
    due_days: int | None = None  # days after invoice, or after EOM/prox month
    discount_days: int | None = None
    discount_pct: float | None = None
    prox_day: int | None = None  # day-of-month in the following month
    eom_extra_days: int | None = None  # days after end of invoice month


@dataclass(frozen=True)
class Schedule:
    terms: Terms
    invoice_date: date
    due_date: date | None
    discount_date: date | None
    ok: bool
    reason: str  # ok, unparsed, missing-date


def _norm(s: str) -> str:
    t = s.strip().upper()
    t = t.replace(",", " ").replace(";", " ").replace(".", " ")
    t = t.replace("_", " ").replace("-", " ")
    t = _SPACE.sub(" ", t).strip()
    for src, dst in _ALIASES.items():
        t = t.replace(src, dst)
    return t


def _add_months(d: date, months: int) -> date:
    m = d.month - 1 + months
    y = d.year + m // 12
    m = m % 12 + 1
    last = calendar.monthrange(y, m)[1]
    return date(y, m, min(d.day, last))


def _end_of_month(d: date) -> date:
    return date(d.year, d.month, calendar.monthrange(d.year, d.month)[1])


def _clamp_day(y: int, m: int, day: int) -> date:
    last = calendar.monthrange(y, m)[1]
    return date(y, m, min(day, last))


_NET = re.compile(r"^(?:NET|N)\s*(\d+)$")
_DAYS = re.compile(r"^(\d+)\s+DAYS?$")
_DISC_NET = re.compile(
    r"^(\d+(?:\.\d+)?)\s*/\s*(\d+)\s+(?:NET|N)\s*(\d+)$"
)
_NET_EOM = re.compile(r"^(?:NET|N)\s*(\d+)\s+EOM$")
_DISC_EOM = re.compile(r"^(\d+(?:\.\d+)?)\s*/\s*(\d+)\s+EOM$")
_EOM_ONLY = re.compile(r"^EOM$")
_PROX = re.compile(r"^(\d+)(?:ST|ND|RD|TH)?\s+PROX$")
_CASH = {"COD", "CIA", "CBD", "CWO", "PIA", "RECEIPT"}


def parse_terms(s: str) -> Terms:
    raw = s
    t = _norm(s)
    if t == "":
        return Terms(raw, "unknown")
    if t in _CASH:
        kind = "receipt" if t == "RECEIPT" else "cash"
        return Terms(raw, kind, due_days=0)
    m = _DISC_NET.match(t)
    if m:
        return Terms(
            raw,
            "net",
            due_days=int(m.group(3)),
            discount_days=int(m.group(2)),
            discount_pct=float(m.group(1)),
        )
    m = _NET.match(t)
    if m:
        return Terms(raw, "net", due_days=int(m.group(1)))
    m = _DAYS.match(t)
    if m:
        return Terms(raw, "net", due_days=int(m.group(1)))
    m = _DISC_EOM.match(t)
    if m:
        return Terms(
            raw,
            "eom",
            discount_days=int(m.group(2)),
            discount_pct=float(m.group(1)),
            eom_extra_days=int(m.group(2)),  # discount window from EOM
        )
    m = _NET_EOM.match(t)
    if m:
        return Terms(raw, "eom", eom_extra_days=int(m.group(1)))
    if _EOM_ONLY.match(t):
        return Terms(raw, "eom", eom_extra_days=0)
    m = _PROX.match(t)
    if m:
        return Terms(raw, "prox", prox_day=int(m.group(1)))
    return Terms(raw, "unknown")


def schedule(invoice: date, terms: Terms) -> Schedule:
    if terms.kind == "unknown":
        return Schedule(terms, invoice, None, None, False, "unparsed")
    if terms.kind in {"net", "receipt", "cash"}:
        due = invoice + timedelta(days=terms.due_days or 0)
        disc = invoice + timedelta(days=terms.discount_days) if terms.discount_days is not None else None
        return Schedule(terms, invoice, due, disc, True, "ok")
    if terms.kind == "eom":
        eom = _end_of_month(invoice)
        extra = terms.eom_extra_days or 0
        due = eom + timedelta(days=extra)
        disc = None
        if terms.discount_days is not None and terms.kind == "eom" and terms.discount_pct is not None:
            # 2/10 EOM: discount 10 days after EOM; due is often also EOM+10 unless a net is given.
            # With only 2/10 EOM we treat due as EOM+10 as well (common short form).
            due = eom + timedelta(days=terms.discount_days)
            disc = eom + timedelta(days=terms.discount_days)
        return Schedule(terms, invoice, due, disc, True, "ok")
    if terms.kind == "prox":
        nxt = _add_months(date(invoice.year, invoice.month, 1), 1)
        due = _clamp_day(nxt.year, nxt.month, terms.prox_day or 1)
        return Schedule(terms, invoice, due, None, True, "ok")
    return Schedule(terms, invoice, None, None, False, "unparsed")


def parse_date(s: str) -> date | None:
    t = s.strip()
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", t)
    if not m:
        return None
    y, mo, d = map(int, m.groups())
    try:
        return date(y, mo, d)
    except ValueError:
        return None
