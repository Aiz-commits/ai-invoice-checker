"""Open an invoice file as one image (first page only in v1)."""
from __future__ import annotations

from pathlib import Path

from PIL import Image


def load_first_page(path: Path) -> tuple[Image.Image, int]:
    """Return (first page as RGB image, total pages). PDFs are rendered with pypdfium2."""
    path = Path(path)
    if path.suffix.lower() == ".pdf":
        import pypdfium2 as pdfium

        pdf = pdfium.PdfDocument(str(path))
        try:
            pages = len(pdf)
            image = pdf[0].render(scale=2).to_pil().convert("RGB")
        finally:
            pdf.close()
        return image, pages
    with Image.open(path) as img:
        return img.convert("RGB"), 1
