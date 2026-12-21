"""Turn the text printed on an invoice into clean values (amounts, dates, names)."""
from __future__ import annotations

import re
import unicodedata
from datetime import date
from decimal import Decimal, InvalidOperation

_FR_MONTHS = {
    "janvier": 1, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6,
    "juillet": 7, "aout": 8, "septembre": 9, "octobre": 10, "novembre": 11, "decembre": 12,
    "janv": 1, "fevr": 2, "fev": 2, "avr": 4, "juil": 7, "sept": 9,
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6, "jul": 7, "aug": 8,
    "sep": 9, "oct": 10, "nov": 11, "dec": 12,
    "january": 1, "february": 2, "march": 3, "april": 4, "june": 6, "july": 7,
    "august": 8, "september": 9, "october": 10, "november": 11, "december": 12,
}
_TWO_DP = Decimal("0.01")


def _strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


def parse_amount(text: str | None) -> Decimal | None:
    """'1 234,56 DH' -> Decimal('1234.56'). Returns None when no number is found."""
    if text is None:
        return None
    s = str(text).replace("\u00a0", " ").replace("\u202f", " ")
    s = s.replace("\u2212", "-").replace("\u2013", "-")
    negative = "-" in s.split(next((c for c in s if c.isdigit()), "\0"))[0]
    negative = negative or bool(re.search(r"\d\s*-\s*$", s))  # credit printed as '1,487.89-'
    negative = negative or bool(re.search(r"\(\s*\d[\d\s.,]*\)", s))  # accountants' (1 200,00)
    body = re.sub(r"[^\d.,]", "", s)
    if not re.search(r"\d", body):
        return None
    body = body.strip(".,")
    m = re.search(r"[.,](\d{1,2})$", body)
    if m:
        int_part = re.sub(r"[.,]", "", body[: m.start()])
        number = f"{int_part or '0'}.{m.group(1)}"
    else:
        number = re.sub(r"[.,]", "", body)
    try:
        value = Decimal(number).quantize(_TWO_DP)
    except InvalidOperation:
        return None
    return -value if negative else value


def parse_date(text: str | None) -> date | None:
    """Day-first numeric dates, ISO dates and '14 mars 2025'. Invalid dates -> None."""
    if not text:
        return None
    s = _strip_accents(str(text)).lower().strip()
    try:
        m = re.search(r"(?<![\d/.-])(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?!\d)", s)
        if m:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        m = re.search(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{2,4})", s)
        if m:
            year = int(m.group(3))
            year += 2000 if year < 100 else 0
            return date(year, int(m.group(2)), int(m.group(1)))
        m = re.search(r"(?<!\d)(\d{1,2})(?:er)?[\s\-/]+([a-z]+)\.?[\s\-/]+(\d{4}|\d{2})(?!\d)", s)
        if m and m.group(2) in _FR_MONTHS:
            year = int(m.group(3))
            year += 2000 if year < 100 else 0
            return date(year, _FR_MONTHS[m.group(2)], int(m.group(1)))
    except ValueError:
        return None
    return None


def normalise_name(text: str | None) -> str:
    """Lower-case, no punctuation, single spaces."""
    if not text:
        return ""
    s = re.sub(r"[^\w\s]", "", _strip_accents(str(text)).lower())
    return re.sub(r"\s+", " ", s).strip()
