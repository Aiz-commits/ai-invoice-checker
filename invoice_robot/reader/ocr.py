"""Baseline reader: plain Tesseract OCR + simple keyword rules. Used to compare against the AI."""
from __future__ import annotations

import os
import re
import shutil
import unicodedata
from decimal import Decimal
from pathlib import Path

from PIL import Image, ImageOps

from invoice_robot.models import Invoice
from invoice_robot.normalise import parse_amount, parse_date
from invoice_robot.reader.images import load_first_page

_PERCENT = re.compile(r"\d+(?:[.,]\d+)?\s*%")
_AMOUNT = re.compile(r"\d{1,3}(?:[ .,]\d{3})+(?:[.,]\d{1,2})?|\d+(?:[.,]\d{1,2})?")
_TOTAL_STRONG = re.compile(r"\b(TTC|NET A PAYER|GRAND TOTAL|TOTAL DUE|AMOUNT DUE)\b")
_TOTAL = re.compile(r"\bTOTAL\b")
_SUBTOTAL = re.compile(r"\b(HT|SUB[- ]?TOTAL|SUB ?TTL|SOUS[- ]TOTAL)\b")
# PB1 = Indonesian restaurant tax, the usual tax label on CORD receipts.
_TAX = re.compile(r"\b(TVA|TAX|GST|VAT|PPN|PB ?-?[1I])\b")
# Counts, not money: "TOTAL ITEM 1", "TOTAL QTY 2.00", "TOTAL DISC".
_TOTAL_NOT_MONEY = re.compile(r"\bTOTAL\s*(QTY|QUANTITY|ITEMS?|DISC\w*)\b")
_HAS_LETTERS = re.compile(r"[A-Za-z]{2}")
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
    for i, line in enumerate(lines):
        up = _upper_plain(line)
        nxt = lines[i + 1] if i + 1 < len(lines) else ""

        def amount(line=line, nxt=nxt):
            # Label alone on its line: Tesseract often puts the amount on the next line.
            return _last_amount(line) or (_last_amount(nxt) if not _HAS_LETTERS.search(nxt) else None)
        if found["supplier"] is None and re.search(r"[A-Za-z]{2}", line) and not _NOT_SUPPLIER.search(up):
            found["supplier"] = line
        if found["date"] is None:
            found["date"] = parse_date(line)
        if _TOTAL_NOT_MONEY.search(up):
            continue
        if _SUBTOTAL.search(up) and not _TOTAL_STRONG.search(up):
            found["ht"] = found["ht"] or amount()
        elif _TAX.search(up) and not _TOTAL.search(up):
            found["tva"] = found["tva"] or amount()
        elif _TOTAL_STRONG.search(up):
            strong_total = amount() or strong_total
        elif _TOTAL.search(up):
            plain_total = amount() or plain_total
    found["ttc"] = strong_total or plain_total
    return found


WINDOWS_DEFAULTS = (r"C:\Program Files\Tesseract-OCR\tesseract.exe",
                    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe")
# Project-local language data (git-ignored): fra + eng, so no admin rights are needed.
LOCAL_TESSDATA = Path(__file__).resolve().parents[2] / "tessdata"


def find_tesseract() -> str | None:
    """Tesseract on PATH, else the standard Windows install folder, else None."""
    found = shutil.which("tesseract")
    if found:
        return found
    return next((p for p in WINDOWS_DEFAULTS if Path(p).is_file()), None)


def _installed_languages() -> list[str]:
    import pytesseract

    return pytesseract.get_languages(config="")


def tess_options(tessdata: Path = LOCAL_TESSDATA, installed=_installed_languages) -> tuple[str, str | None]:
    """(lang, tessdata dir): French + English from the local folder, else from the system, else English only.

    The folder goes through TESSDATA_PREFIX, not --tessdata-dir: on Windows pytesseract keeps
    quotes around a quoted path and Tesseract then cannot open it."""
    if (tessdata / "fra.traineddata").is_file() and (tessdata / "eng.traineddata").is_file():
        return "fra+eng", str(tessdata)
    try:
        has_french = {"fra", "eng"} <= set(installed())
    except Exception:  # Tesseract missing or too old to list its languages
        has_french = False
    return ("fra+eng" if has_french else "eng"), None


# psm 6 = one uniform block: keeps each receipt row (label + amount) on one line.
TESS_CONFIG = "--psm 6"


def prepare_image(image: Image.Image, min_width: int = 1600) -> Image.Image:
    """Standard OCR clean-up: grayscale, upscale small photos, stretch contrast."""
    gray = ImageOps.grayscale(image)
    if gray.width < min_width:
        gray = gray.resize((min_width, round(gray.height * min_width / gray.width)), Image.LANCZOS)
    return ImageOps.autocontrast(gray)


class OCRReader:
    def read(self, path: Path) -> Invoice:
        import pytesseract

        exe = find_tesseract()
        if exe:
            pytesseract.pytesseract.tesseract_cmd = exe
        lang, tessdata = tess_options()
        if tessdata:
            os.environ["TESSDATA_PREFIX"] = tessdata
        image, pages = load_first_page(path)
        text = pytesseract.image_to_string(prepare_image(image), lang=lang, config=TESS_CONFIG)
        f = extract_fields_from_text(text)
        return Invoice(supplier=f["supplier"], invoice_number=None, date=f["date"], ht=f["ht"],
                       tva=f["tva"], ttc=f["ttc"], vat_rate=None, currency=None, country=None,
                       source_text=text, pages_total=pages)
