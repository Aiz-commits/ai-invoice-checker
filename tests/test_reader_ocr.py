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


def test_find_tesseract_falls_back_to_windows_default(monkeypatch, tmp_path):
    from invoice_robot.reader import ocr
    exe = tmp_path / "tesseract.exe"
    exe.write_text("")
    monkeypatch.setattr(ocr.shutil, "which", lambda name: None)
    monkeypatch.setattr(ocr, "WINDOWS_DEFAULTS", (str(exe),))
    assert ocr.find_tesseract() == str(exe)


def test_find_tesseract_none_when_missing(monkeypatch):
    from invoice_robot.reader import ocr
    monkeypatch.setattr(ocr.shutil, "which", lambda name: None)
    monkeypatch.setattr(ocr, "WINDOWS_DEFAULTS", ("Z:/nope/tesseract.exe",))
    assert ocr.find_tesseract() is None


def test_tess_options_prefers_local_french(tmp_path):
    from invoice_robot.reader.ocr import tess_options
    (tmp_path / "fra.traineddata").write_text("")
    (tmp_path / "eng.traineddata").write_text("")
    assert tess_options(tmp_path) == ("fra+eng", str(tmp_path))


def test_tess_options_english_only_without_local_data(tmp_path):
    from invoice_robot.reader.ocr import tess_options
    assert tess_options(tmp_path / "missing") == ("eng", None)


def _has_tesseract():
    from invoice_robot.reader.ocr import find_tesseract
    return find_tesseract() is not None


@pytest.mark.skipif(not _has_tesseract(), reason="Tesseract not installed")
def test_ocr_reader_runs_on_image(tmp_path):
    from PIL import Image, ImageDraw

    from invoice_robot.reader.ocr import OCRReader
    p = tmp_path / "t.png"
    img = Image.new("RGB", (600, 120), "white")
    ImageDraw.Draw(img).text((10, 40), "TOTAL 48.23", fill="black")
    img.save(p)
    inv = OCRReader().read(p)
    assert inv.read_ok


def test_subttl_abbreviation_is_subtotal():
    f = extract_fields_from_text("SUBTTL 28.182\nTOTAL 31.000")
    assert f["ht"] == Decimal("28182.00")


def test_indonesian_pb1_is_tax():
    for label in ("PB1", "PBI", "PB-1", "Pbi"):
        f = extract_fields_from_text(f"Subtotal 26,818\n{label} 2,681\nTotal 29,500")
        assert f["tva"] == Decimal("2681.00"), label


def test_total_item_and_qty_lines_do_not_overwrite_total():
    f = extract_fields_from_text("Total 29,500\nCASH 29,500\nTotal Item 1\nTotal Qty 2.00")
    assert f["ttc"] == Decimal("29500.00")


def test_amount_on_next_line_after_bare_label():
    f = extract_fields_from_text("SUBTOTAL\n11,000\nTOTAL\n11,000")
    assert f["ht"] == Decimal("11000.00")
    assert f["ttc"] == Decimal("11000.00")


def test_prepare_image_grayscale_and_upscaled():
    from PIL import Image

    from invoice_robot.reader.ocr import prepare_image
    out = prepare_image(Image.new("RGB", (432, 648), "white"))
    assert out.mode == "L"
    assert out.width == 1600 and out.height == 2400


def test_prepare_image_keeps_large_images():
    from PIL import Image

    from invoice_robot.reader.ocr import prepare_image
    assert prepare_image(Image.new("RGB", (2304, 4096), "white")).size == (2304, 4096)


def test_system_french_pack_is_used_when_there_is_no_local_folder(tmp_path):
    from invoice_robot.reader.ocr import tess_options
    assert tess_options(tmp_path, installed=lambda: ["eng", "fra", "osd"]) == ("fra+eng", None)
    assert tess_options(tmp_path, installed=lambda: ["eng", "osd"]) == ("eng", None)

    def broken():
        raise RuntimeError("tesseract not found")
    assert tess_options(tmp_path, installed=broken) == ("eng", None)
