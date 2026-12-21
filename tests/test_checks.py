from datetime import date, timedelta
from decimal import Decimal as D

from invoice_robot.checks import run_checks, status
from invoice_robot.models import Flag, Invoice

TODAY = date(2026, 12, 20)


def inv(**kw):
    base = dict(supplier="SARL Atlas", invoice_number="F-1", date=date(2026, 12, 1),
                ht=D("1000.00"), tva=D("200.00"), ttc=D("1200.00"), vat_rate=None,
                currency="MAD", country="MA")
    base.update(kw)
    return Invoice(**base)


def codes(flags):
    return {f.code for f in flags}


def test_clean_invoice_has_no_flags():
    assert run_checks(inv(), [], TODAY) == []


def test_c1_sum_broken():
    flags = run_checks(inv(ht=D("850.00"), tva=D("150.00"), ttc=D("1020.00")), [], TODAY)
    c1 = [f for f in flags if f.code == "C1"]
    assert c1 and c1[0].level == "error" and "HT + TVA ≠ TTC" in c1[0].message_fr


def test_c1_rounding_allowed():
    assert "C1" not in codes(run_checks(inv(ht=D("100.00"), tva=D("20.00"), ttc=D("120.01")), [], TODAY))


def test_c2_bad_rate_morocco():
    flags = run_checks(inv(tva=D("180.00"), ttc=D("1180.00")), [], TODAY)
    assert [f.level for f in flags if f.code == "C2"] == ["warn"]


def test_c2_valid_rates_pass():
    for rate in (20, 10, 0):
        assert "C2" not in codes(_at(rate, date(2026, 12, 1)))


def _at(rate, day, today=TODAY):
    tva = D(rate) * 10
    return run_checks(inv(date=day, tva=tva, ttc=D("1000") + tva), [], today)


def test_c2_uses_the_rates_of_the_invoice_year():
    assert "C2" in codes(_at(14, date(2026, 3, 1))) and "C2" in codes(_at(7, date(2026, 3, 1)))
    assert "C2" not in codes(_at(18, date(2025, 3, 1))) and "C2" in codes(_at(14, date(2025, 3, 1)))
    assert "C2" not in codes(_at(16, date(2024, 12, 30))) and "C2" in codes(_at(18, date(2024, 12, 30)))
    assert "C2" not in codes(_at(14, date(2023, 6, 1))) and "C2" not in codes(_at(7, date(2023, 6, 1)))


def test_c2_without_a_date_uses_today_and_names_the_year():
    flag = next(f for f in _at(14, None) if f.code == "C2")
    assert "2026" in flag.message_fr and "20 % / 10 %" in flag.message_fr


def test_c2_skipped_non_ma():
    assert "C2" not in codes(run_checks(inv(tva=D("180.00"), ttc=D("1180.00"), country="MY"), [], TODAY))


def test_c3_duplicate_number():
    earlier = [inv(supplier="sarl atlas.")]
    assert [f.level for f in run_checks(inv(), earlier, TODAY) if f.code == "C3"] == ["error"]


def test_c3_duplicate_date_total():
    earlier = [inv(invoice_number="OTHER")]
    assert "C3" in codes(run_checks(inv(invoice_number=None), earlier, TODAY))


def test_c3_different_supplier_not_duplicate():
    assert "C3" not in codes(run_checks(inv(), [inv(supplier="Autre SA")], TODAY))


def test_c4_missing():
    flags = run_checks(inv(supplier=None), [], TODAY)
    assert [f.level for f in flags if f.code == "C4"] == ["warn"]


def test_c5_future_and_too_old():
    assert "C5" in codes(run_checks(inv(date=TODAY + timedelta(days=1)), [], TODAY))
    assert "C5" in codes(run_checks(inv(date=TODAY - timedelta(days=731)), [], TODAY))


def test_missing_amounts_do_not_crash():
    flags = run_checks(inv(ht=None, tva=None), [], TODAY)
    assert "C2" not in codes(flags)
    assert [f.level for f in flags if f.code == "C1"] == ["warn"] and "non contrôlé" in flags[0].message_fr


def test_c2_uses_the_currency_when_the_country_is_unknown():
    bad = dict(tva=D("130.00"), ttc=D("1130.00"), country=None)
    assert "taux marocains" in run_checks(inv(currency="MAD", **bad), [], TODAY)[0].message_fr
    assert "C2" not in codes(run_checks(inv(currency="EUR", **bad), [], TODAY))
    unknown = [f for f in run_checks(inv(currency=None, **bad), [], TODAY) if f.code == "C2"]
    assert unknown and "non contrôlé" in unknown[0].message_fr


def test_c3_placeholder_numbers_are_not_duplicates():
    for number in ("N/A", "-", "null", "0"):
        other = inv(invoice_number=number, date=date(2026, 11, 1), ttc=D("5.00"))
        assert "C3" not in codes(run_checks(inv(invoice_number=number), [other], TODAY)), number


def test_status():
    w, e = Flag("C4", "warn", "x"), Flag("C1", "error", "y")
    assert status([]) == "ok"
    assert status([w]) == "warn"
    assert status([w, e]) == "error"
