import shutil
from datetime import date
from decimal import Decimal

import pytest

from invoice_robot.reader.ocr import extract_fields_from_text

FR = "SARL Atlas\nFacture N° F-0192\nDate: 14/03/2025\nTotal HT 1 000,00\nTVA 20% 200,00\nTOTAL TTC : 1 200,00 DH"
EN = "SHOP\n12/01/2019\nSUBTOTAL 45.50\nGST 6% 2.73\nTOTAL 48.23"


def test_extract_french():
    f = extract_fields_from_text(FR)
    assert f["ttc"] == Decimal("1200.00")
    assert f["tva"] == Decimal("200.00")
    assert f["ht"] == Decimal("1000.00")
    assert f["date"] == date(2025, 3, 14)
    assert f["supplier"] == "SARL Atlas"


def test_extract_english_receipt():
    f = extract_fields_from_text(EN)
    assert f["ttc"] == Decimal("48.23") and f["tva"] == Decimal("2.73") and f["ht"] == Decimal("45.50")


def test_tax_line_percent_is_not_the_amount():
    assert extract_fields_from_text("TVA 20%\nTOTAL 120,00")["tva"] is None


def test_empty_text():
    f = extract_fields_from_text("")
    assert all(f[k] is None for k in ("ttc", "tva", "ht", "date", "supplier"))


@pytest.mark.skipif(shutil.which("tesseract") is None, reason="Tesseract not installed")
def test_ocr_reader_runs_on_image(tmp_path):
    from PIL import Image, ImageDraw

    from invoice_robot.reader.ocr import OCRReader
    p = tmp_path / "t.png"
    img = Image.new("RGB", (600, 120), "white")
    ImageDraw.Draw(img).text((10, 40), "TOTAL 48.23", fill="black")
    img.save(p)
    inv = OCRReader().read(p)
    assert inv.read_ok
