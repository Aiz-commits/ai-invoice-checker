from datetime import date
from decimal import Decimal

import pytest

from invoice_robot.normalise import normalise_name, parse_amount, parse_date


@pytest.mark.parametrize("raw,expected", [
    ("1 234,56 DH", Decimal("1234.56")),
    ("1.234,56 MAD", Decimal("1234.56")),
    ("1,234.56", Decimal("1234.56")),
    ("RM 12.50", Decimal("12.50")),
    ("200", Decimal("200.00")),
    ("45.500", Decimal("45500.00")),   # CORD rupiah: dot = thousands
    ("-12,00", Decimal("-12.00")),
    ("", None),
    (None, None),
    ("abc", None),
])
def test_parse_amount(raw, expected):
    assert parse_amount(raw) == expected


def test_parse_amount_has_two_decimals():
    assert str(parse_amount("200")) == "200.00"


@pytest.mark.parametrize("raw,expected", [
    ("14/03/2025", date(2025, 3, 14)),
    ("2025-03-14", date(2025, 3, 14)),
    ("14 mars 2025", date(2025, 3, 14)),
    ("14-03-2025", date(2025, 3, 14)),
    ("14.03.25", date(2025, 3, 14)),
    ("31/02/2025", None),
    ("", None),
    (None, None),
])
def test_parse_date(raw, expected):
    assert parse_date(raw) == expected


def test_normalise_name():
    assert normalise_name("  SARL Atlas, S.A. ") == "sarl atlas sa"
    assert normalise_name(None) == ""


def test_trailing_minus_is_a_credit_but_dash_cents_is_not():
    from decimal import Decimal

    from invoice_robot.normalise import parse_amount
    assert parse_amount("1,487.89-") == Decimal("-1487.89")
    assert parse_amount("$ 1,487.89 -") == Decimal("-1487.89")
    assert parse_amount("1.740,-") == Decimal("1740.00")  # Belgian/Dutch 'no cents'
    assert parse_amount("31.000") == Decimal("31000.00")


def test_credit_amounts_with_other_minus_signs_and_parentheses():
    from decimal import Decimal

    from invoice_robot.normalise import parse_amount
    for text in ("\u22121 200,00", "\u20131 200,00", "(1 200,00)", "(1 200,00) DH", "-1 200,00"):
        assert parse_amount(text) == Decimal("-1200.00"), text
    assert parse_amount("1 200,00 (TTC)") == Decimal("1200.00")


def test_common_french_date_forms():
    from datetime import date

    from invoice_robot.normalise import parse_date
    for text, want in (("1er mars 2026", date(2026, 3, 1)), ("14 févr. 2026", date(2026, 2, 14)),
                       ("15 juil. 2026", date(2026, 7, 15)), ("14 sept. 2026", date(2026, 9, 14)),
                       ("14-MAR-2026", date(2026, 3, 14)), ("28 MAR 18", date(2018, 3, 28)),
                       ("14/03/2026-10.30", date(2026, 3, 14)), ("3 déc. 2025", date(2025, 12, 3)),
                       ("2026-03-14 10:30", date(2026, 3, 14)), ("12 articles 2026", None)):
        assert parse_date(text) == want, text
