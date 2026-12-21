"""Real Gemini answers for three CORD receipts (CC BY 4.0), recorded on 2026-12-21."""
from decimal import Decimal as D
from pathlib import Path

import pytest
from PIL import Image

from invoice_robot.pipeline import process_files
from invoice_robot.reader.ai import AIReader

FIXTURES = Path(__file__).parent / "fixtures" / "ai_responses"


class _Client:
    def __init__(self, text):
        self.models = self
        self._text = text

    def generate_content(self, **_):
        return type("R", (), {"text": self._text})()


@pytest.mark.parametrize("name, ht, tva, ttc, codes", [
    ("cord-test-005", "28182", "2818", "31000", {"C4"}),
    ("cord-test-000", "60000", "5455", "60000", {"C1", "C4"}),  # tax already inside the subtotal
    ("cord-validation-003", "28000", "0", "28000", {"C4"}),
])
def test_recorded_answer_goes_through_the_whole_pipeline(tmp_path, name, ht, tva, ttc, codes):
    from datetime import date
    image = tmp_path / "r.png"
    Image.new("RGB", (10, 10)).save(image)
    text = (FIXTURES / f"{name}.txt").read_text(encoding="utf-8")
    [result] = process_files([image], AIReader(_Client(text), "m"), date(2026, 12, 21))
    inv = result.invoice
    assert (inv.ht, inv.tva, inv.ttc) == (D(ht), D(tva), D(ttc))
    assert {f.code for f in result.flags} == codes
