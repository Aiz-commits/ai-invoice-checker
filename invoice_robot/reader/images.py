"""Open an invoice file as one image (first page only in v1)."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageOps

MAX_PIXELS = 50_000_000  # about 7000 x 7000: more than any phone photo needs
MAX_PDF_SIDE = 4000


def load_first_page(path: Path) -> tuple[Image.Image, int]:
    """Return (first page as RGB image, total pages). PDFs are rendered with pypdfium2."""
    path = Path(path)
    if path.suffix.lower() == ".pdf":
        import pypdfium2 as pdfium

        pdf = pdfium.PdfDocument(str(path))
        try:
            pages = len(pdf)
            page = pdf[0]
            scale = min(2, MAX_PDF_SIDE / max(page.get_size()))  # an A4 page is about 1700 px high
            image = page.render(scale=scale).to_pil().convert("RGB")
        finally:
            pdf.close()
        return image, pages
    with Image.open(path) as img:
        if img.width * img.height > MAX_PIXELS:
            raise ValueError(f"image too large: {img.width} x {img.height}")
        img = ImageOps.exif_transpose(img)  # phone photos store their rotation separately
        if img.mode in ("RGBA", "LA", "PA") or "transparency" in img.info:
            img = img.convert("RGBA")
            white = Image.new("RGBA", img.size, "white")
            img = Image.alpha_composite(white, img)
        return img.convert("RGB"), 1
