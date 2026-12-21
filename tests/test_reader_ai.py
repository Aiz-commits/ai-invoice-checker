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


def test_with_retry_retries_overload_then_succeeds():
    from invoice_robot.reader.ai import with_retry
    calls, waits = [], []

    def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise RuntimeError("503 UNAVAILABLE. high demand")
        return "ok"
    assert with_retry(flaky, tries=5, base_wait=10, sleep=waits.append) == "ok"
    assert len(calls) == 3
    assert waits == [10, 20]


def test_with_retry_gives_up_after_tries():
    from invoice_robot.reader.ai import with_retry

    def always():
        raise RuntimeError("503 UNAVAILABLE")
    with pytest.raises(RuntimeError):
        with_retry(always, tries=3, base_wait=1, sleep=lambda s: None)


def test_with_retry_does_not_retry_quota():
    from invoice_robot.reader.ai import with_retry
    calls = []

    def quota():
        calls.append(1)
        raise RuntimeError("429 RESOURCE_EXHAUSTED")
    with pytest.raises(RuntimeError):
        with_retry(quota, tries=5, base_wait=1, sleep=lambda s: None)
    assert len(calls) == 1


def test_with_retry_waits_a_minute_on_the_per_minute_limit():
    from invoice_robot.reader.ai import with_retry
    waits, calls = [], []

    def busy():
        calls.append(1)
        if len(calls) < 3:
            raise RuntimeError("429 RESOURCE_EXHAUSTED quotaId GenerateRequestsPerMinutePerProjectPerModel-FreeTier")
        return "ok"
    assert with_retry(busy, base_wait=1, sleep=waits.append) == "ok"
    assert waits == [60, 60]


def test_with_retry_stops_at_once_when_the_daily_limit_is_also_hit():
    from invoice_robot.reader.ai import with_retry
    calls = []

    def quota():
        calls.append(1)
        raise RuntimeError("429 RequestsPerMinute ... GenerateRequestsPerDayPerProjectPerModel-FreeTier")
    with pytest.raises(RuntimeError):
        with_retry(quota, sleep=lambda s: None)
    assert len(calls) == 1


def test_country_names_and_wrong_types_from_the_ai():
    from invoice_robot.reader.ai import KEYS, _to_invoice

    def read(**kw):
        return _to_invoice({**dict.fromkeys(KEYS), **kw}, 1)
    assert [read(country=c).country for c in ("Morocco", "maroc", "MAR", "ma", "FR", "Germany", None)] == [
        "MA", "MA", "MA", "MA", "FR", None, None]
    odd = read(ttc=["1 200,00", "100,00"], supplier={"name": "Atlas"}, invoice_number=1042, ht=1000.5)
    assert odd.ttc is None and odd.supplier is None and odd.invoice_number == "1042" and str(odd.ht) == "1000.50"
