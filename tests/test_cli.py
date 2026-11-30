import json
from pathlib import Path
from pay_terms.cli import main

EX = Path(__file__).resolve().parents[1] / "examples"


def test_date_cmd(capsys):
    assert main(["date", "2026-01-15", "Net 30"]) == 0
    assert "2026-02-14" in capsys.readouterr().out


def test_unparsed_terms():
    assert main(["date", "2026-01-15", "as agreed"]) == 1


def test_bad_date():
    assert main(["date", "15/01/2026", "Net 30"]) == 2


def test_csv_clean():
    assert main(["csv", str(EX / "invoices-clean.csv")]) == 0


def test_csv_messy(capsys):
    assert main(["csv", str(EX / "invoices.csv"), "--format", "json"]) == 1
    data = json.loads(capsys.readouterr().out)
    reasons = {r["reason"] for r in data["results"] if not r["ok"]}
    assert "unparsed" in reasons


def test_missing():
    assert main(["csv", "/no/invoices.csv"]) == 2
