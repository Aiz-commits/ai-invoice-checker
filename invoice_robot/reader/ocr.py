"""Baseline reader: plain Tesseract OCR + simple keyword rules. Used to compare against the AI."""
from __future__ import annotations

import re
import unicodedata
from decimal import Decimal
from pathlib import Path

from invoice_robot.models import Invoice
from invoice_robot.normalise import parse_amount, parse_date
from invoice_robot.reader.images import load_first_page

_PERCENT = re.compile(r"\d+(?:[.,]\d+)?\s*%")
_AMOUNT = re.compile(r"\d{1,3}(?:[ .,]\d{3})+(?:[.,]\d{1,2})?|\d+(?:[.,]\d{1,2})?")
_TOTAL_STRONG = re.compile(r"\b(TTC|NET A PAYER|GRAND TOTAL|TOTAL DUE|AMOUNT DUE)\b")
_TOTAL = re.compile(r"\bTOTAL\b")
_SUBTOTAL = re.compile(r"\b(HT|SUB ?TOTAL|SOUS[- ]TOTAL)\b")
_TAX = re.compile(r"\b(TVA|TAX|GST|VAT|PPN)\b")
_NOT_SUPPLIER = re.compile(r"\b(FACTURE|INVOICE|RECEIPT|RECU|DATE|TEL|TOTAL)\b")


def _upper_plain(line: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", line) if not unicodedata.combining(c)).upper()


def _last_amount(line: str) -> Decimal | None:
    matches = _AMOUNT.findall(_PERCENT.sub(" ", line))
    return parse_amount(matches[-1]) if matches else None


def extract_fields_from_text(text: str) -> dict:
    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    found = {"supplier": None, "date": None, "ht": None, "tva": None, "ttc": None}
    strong_total = plain_total = None
    for line in lines:
        up = _upper_plain(line)
        if found["supplier"] is None and re.search(r"[A-Za-z]{2}", line) and not _NOT_SUPPLIER.search(up):
            found["supplier"] = line
        if found["date"] is None:
            found["date"] = parse_date(line)
        if _SUBTOTAL.search(up) and not _TOTAL_STRONG.search(up):
            found["ht"] = found["ht"] or _last_amount(line)
        elif _TAX.search(up) and not _TOTAL.search(up):
            found["tva"] = found["tva"] or _last_amount(line)
        elif _TOTAL_STRONG.search(up):
            strong_total = _last_amount(line) or strong_total
        elif _TOTAL.search(up):
            plain_total = _last_amount(line) or plain_total
    found["ttc"] = strong_total or plain_total
    return found


class OCRReader:
    def read(self, path: Path) -> Invoice:
        import pytesseract

        image, pages = load_first_page(path)
        text = pytesseract.image_to_string(image, lang="fra+eng")
        f = extract_fields_from_text(text)
        return Invoice(supplier=f["supplier"], invoice_number=None, date=f["date"], ht=f["ht"],
                       tva=f["tva"], ttc=f["ttc"], vat_rate=None, currency=None, country=None,
                       source_text=text, pages_total=pages)
