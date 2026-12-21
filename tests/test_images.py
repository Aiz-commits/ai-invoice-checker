import pytest
from PIL import Image

from invoice_robot.reader import images
from invoice_robot.reader.images import load_first_page


def test_phone_photo_is_turned_upright(tmp_path):
    img = Image.new("RGB", (400, 200))
    exif = img.getexif()
    exif[0x0112] = 6  # taken with the phone held upright
    img.save(tmp_path / "p.jpg", exif=exif)
    assert load_first_page(tmp_path / "p.jpg")[0].size == (200, 400)


def test_transparent_background_becomes_white(tmp_path):
    Image.new("RGBA", (10, 10), (0, 0, 0, 0)).save(tmp_path / "t.png")
    assert load_first_page(tmp_path / "t.png")[0].getpixel((0, 0)) == (255, 255, 255)


def test_huge_image_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(images, "MAX_PIXELS", 50)
    Image.new("RGB", (10, 10)).save(tmp_path / "big.png")
    with pytest.raises(ValueError):
        load_first_page(tmp_path / "big.png")


def test_huge_pdf_page_is_scaled_down(tmp_path):
    import pypdfium2 as pdfium
    pdf = pdfium.PdfDocument.new()
    pdf.new_page(14400, 14400)
    pdf.save(str(tmp_path / "big.pdf"))
    pdf.close()
    image, pages = load_first_page(tmp_path / "big.pdf")
    assert max(image.size) <= images.MAX_PDF_SIDE + 1 and pages == 1
