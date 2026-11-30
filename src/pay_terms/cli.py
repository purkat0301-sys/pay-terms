"""Command line for pay-terms."""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from pathlib import Path

from . import __version__
from .parse import parse_date, parse_terms, schedule


def _open(path: Path) -> io.StringIO:
    data = path.read_bytes()
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return io.StringIO(data.decode("utf-16"))
    return io.StringIO(data.decode("utf-8-sig"))


def _col(headers: list[str], aliases: tuple[str, ...], explicit: str | None) -> str | None:
    lower = {h.lower().strip().replace(" ", "_"): h for h in headers}
    if explicit:
        return lower.get(explicit.lower().replace(" ", "_")) if explicit not in headers else explicit
    for a in aliases:
        if a in lower:
            return lower[a]
    return None


def _row_out(inv, terms_s, sch) -> dict:
    return {
        "invoice_date": inv.isoformat() if inv else "",
        "terms": terms_s,
        "kind": sch.terms.kind if sch else "",
        "due_date": sch.due_date.isoformat() if sch and sch.due_date else "",
        "discount_date": sch.discount_date.isoformat() if sch and sch.discount_date else "",
        "discount_pct": sch.terms.discount_pct if sch else None,
        "ok": sch.ok if sch else False,
        "reason": sch.reason if sch else "missing-date",
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="pay-terms",
        description="Parse payment terms such as Net 30 or 2/10 Net 30 and compute due and discount dates.",
    )
    p.add_argument("--version", action="version", version=f"pay-terms {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("date", help="compute dates for one invoice date and one terms string")
    t.add_argument("invoice_date", help="YYYY-MM-DD")
    t.add_argument("terms")
    t.add_argument("--format", choices=("text", "json"), default="text")
    s = sub.add_parser("csv", help="add due and discount dates to an invoice CSV")
    s.add_argument("file")
    s.add_argument("--date-col")
    s.add_argument("--terms-col")
    s.add_argument("--format", choices=("text", "json"), default="text")
    a = p.parse_args(argv)
    if a.cmd == "date":
        inv = parse_date(a.invoice_date)
        if inv is None:
            print("error: invoice date must be YYYY-MM-DD", file=sys.stderr)
            return 2
        sch = schedule(inv, parse_terms(a.terms))
        out = _row_out(inv, a.terms, sch)
        if a.format == "json":
            json.dump(out, sys.stdout, indent=2)
            sys.stdout.write("\n")
        else:
            bits = [f"due {out['due_date'] or '—'}"]
            if out["discount_date"]:
                bits.append(f"discount {out['discount_date']} ({out['discount_pct']}%)")
            status = "ok" if out["ok"] else out["reason"]
            print(f"{a.invoice_date} {a.terms!r}: {', '.join(bits)} [{status}]")
        return 0 if sch.ok else 1

    path = Path(a.file)
    try:
        with _open(path) as fh:
            reader = csv.DictReader(fh)
            if not reader.fieldnames:
                raise ValueError(f"{path}: no header row")
            headers = list(reader.fieldnames)
            dcol = _col(headers, ("invoice_date", "date", "inv_date", "issued"), a.date_col)
            tcol = _col(headers, ("terms", "payment_terms", "pay_terms", "term"), a.terms_col)
            if dcol is None or tcol is None:
                raise ValueError(f"{path}: need an invoice date column and a terms column")
            rows = []
            for rec in reader:
                inv = parse_date(rec.get(dcol) or "")
                terms_s = rec.get(tcol) or ""
                if inv is None:
                    rows.append(_row_out(None, terms_s, None))
                    rows[-1]["reason"] = "missing-date" if not (rec.get(dcol) or "").strip() else "bad-date"
                else:
                    rows.append(_row_out(inv, terms_s, schedule(inv, parse_terms(terms_s))))
    except (OSError, ValueError, UnicodeDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    bad = [r for r in rows if not r["ok"]]
    if a.format == "json":
        json.dump({"rows": len(rows), "ok": len(rows) - len(bad), "errors": len(bad), "results": rows}, sys.stdout, indent=2)
        sys.stdout.write("\n")
    else:
        print(f"{len(rows)} invoice(s): {len(rows) - len(bad)} ok, {len(bad)} error(s)")
        print("invoice_date\tterms\tdue_date\tdiscount_date\tstatus")
        for r in rows:
            print(f"{r['invoice_date']}\t{r['terms']}\t{r['due_date']}\t{r['discount_date']}\t{'ok' if r['ok'] else r['reason']}")
    return 1 if bad else 0
