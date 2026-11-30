from datetime import date
from pay_terms.parse import parse_terms, schedule


def test_net_30():
    sch = schedule(date(2026, 1, 15), parse_terms("Net 30"))
    assert sch.ok and sch.due_date == date(2026, 2, 14) and sch.discount_date is None


def test_month_end_calendar():
    # 31 Jan + 30 calendar days = 2 March
    sch = schedule(date(2026, 1, 31), parse_terms("n30"))
    assert sch.due_date == date(2026, 3, 2)


def test_discount():
    sch = schedule(date(2026, 3, 1), parse_terms("2/10 Net 30"))
    assert sch.due_date == date(2026, 3, 31)
    assert sch.discount_date == date(2026, 3, 11)
    assert sch.terms.discount_pct == 2.0


def test_receipt_and_cash():
    inv = date(2026, 5, 1)
    assert schedule(inv, parse_terms("Due on receipt")).due_date == inv
    assert schedule(inv, parse_terms("COD")).due_date == inv
    assert schedule(inv, parse_terms("cash in advance")).due_date == inv


def test_eom():
    sch = schedule(date(2026, 1, 15), parse_terms("EOM"))
    assert sch.due_date == date(2026, 1, 31)
    sch = schedule(date(2026, 1, 15), parse_terms("Net 10 EOM"))
    assert sch.due_date == date(2026, 2, 10)


def test_prox_and_clamp():
    sch = schedule(date(2026, 1, 20), parse_terms("10th prox"))
    assert sch.due_date == date(2026, 2, 10)
    sch = schedule(date(2026, 1, 20), parse_terms("31 prox"))
    assert sch.due_date == date(2026, 2, 28)  # 2026 is not a leap year


def test_unparsed():
    sch = schedule(date(2026, 1, 1), parse_terms("as agreed"))
    assert not sch.ok and sch.reason == "unparsed"
