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
