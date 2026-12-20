import json
from decimal import Decimal
from types import SimpleNamespace

import pytest
from PIL import Image

from invoice_robot.reader.ai import AIReader, parse_ai_json
from invoice_robot.reader.images import load_first_page

KEYS = ["supplier", "invoice_number", "date", "ht", "tva", "ttc", "vat_rate", "currency", "country"]
GOOD = {"supplier": "SARL Atlas", "invoice_number": "F-1", "date": "14/03/2025", "ht": "1 000,00",
        "tva": "200,00", "ttc": "1 200,00", "vat_rate": "20", "currency": "MAD", "country": "MA",
        "raw_text": "SARL Atlas Facture F-1 Total TTC 1 200,00"}


class FakeModels:
    def __init__(self, replies):
        self.replies, self.calls = list(replies), 0

    def generate_content(self, **kwargs):
        self.calls += 1
        return SimpleNamespace(text=self.replies.pop(0))


def fake_client(*replies):
    return SimpleNamespace(models=FakeModels(replies))


@pytest.fixture
def png(tmp_path):
    p = tmp_path / "page.png"
    Image.new("RGB", (40, 40), "white").save(p)
    return p


def test_parse_valid_json():
    d = parse_ai_json(json.dumps(GOOD))
    assert d is not None and all(k in d for k in KEYS)


def test_parse_fenced_json():
    assert parse_ai_json("```json\n" + json.dumps(GOOD) + "\n```")["ttc"] == "1 200,00"


def test_parse_garbage():
    assert parse_ai_json("Sorry I can't") is None
    assert parse_ai_json('{"supplier": "x"}') is None      # missing keys


def test_read_returns_invoice(png):
    client = fake_client(json.dumps(GOOD))
    inv = AIReader(client, "m").read(png)
    assert inv.read_ok and inv.ttc == Decimal("1200.00") and inv.ht == Decimal("1000.00")
    assert inv.date.isoformat() == "2025-03-14" and inv.country == "MA"
    assert "1 200,00" in inv.source_text


def test_read_bad_json_retries_once_then_read_ok_false(png):
    client = fake_client("garbage", "still garbage")
    inv = AIReader(client, "m").read(png)
    assert inv.read_ok is False and client.models.calls == 2


def test_load_first_page_png(png):
    img, pages = load_first_page(png)
    assert pages == 1 and img.size == (40, 40)
