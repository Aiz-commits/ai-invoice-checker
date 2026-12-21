"""AI reader: Gemini looks at the invoice image and returns the printed values as JSON.
The AI only copies text; all checks and math happen later in Python."""
from __future__ import annotations

import io
import json
import re
import time
from pathlib import Path

from invoice_robot.models import Invoice
from invoice_robot.normalise import parse_amount, parse_date
from invoice_robot.reader.images import load_first_page

KEYS = ("supplier", "invoice_number", "date", "ht", "tva", "ttc", "vat_rate", "currency", "country")

PROMPT = """You read one invoice or receipt image. Return ONLY a JSON object with these keys:
supplier (seller name), invoice_number, date, ht (amount before tax / subtotal),
tva (tax / VAT amount), ttc (final total to pay), vat_rate (percent, number only),
currency (code like MAD, EUR, IDR, MYR), country (2-letter code of the seller,
guessed from address or currency), raw_text (all visible text, plain).
Rules: copy amounts and dates exactly as printed; use null when a value is not printed;
never calculate or guess a missing amount. No explanation, JSON only."""


def parse_ai_json(text: str | None) -> dict | None:
    """Strict JSON with every expected key, or None."""
    if not text:
        return None
    cleaned = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", text.strip())
    try:
        data = json.loads(cleaned)
    except (json.JSONDecodeError, ValueError):
        return None
    if not isinstance(data, dict) or not all(k in data for k in KEYS):
        return None
    return data


def _str(value) -> str | None:
    """Text or number as text; anything else (list, object, true/false) counts as not read."""
    if isinstance(value, bool) or not isinstance(value, (str, int, float)) or value == "":
        return None
    return str(value)


def _country(value) -> str | None:
    """2-letter code, or None when the AI did not give one."""
    name = (_str(value) or "").strip().upper()
    if name in {"MAROC", "MOROCCO", "MAR"}:
        return "MA"
    return name if len(name) == 2 else None


def _to_invoice(data: dict, pages: int) -> Invoice:
    return Invoice(
        supplier=_str(data.get("supplier")),
        invoice_number=_str(data.get("invoice_number")),
        date=parse_date(_str(data.get("date"))),
        ht=parse_amount(_str(data.get("ht"))),
        tva=parse_amount(_str(data.get("tva"))),
        ttc=parse_amount(_str(data.get("ttc"))),
        vat_rate=parse_amount(_str(data.get("vat_rate"))),
        currency=_str(data.get("currency")),
        country=_country(data.get("country")),
        source_text=_str(data.get("raw_text")),
        pages_total=pages,
    )


OVERLOAD_MARKERS = ("503", "UNAVAILABLE", "overloaded")
MINUTE_WAIT = 60


def _retry_wait(message: str, overload_wait: float) -> float | None:
    """Seconds to wait before a retry, or None when retrying is pointless (daily quota, bad key...)."""
    if "PerDay" in message:
        return None
    if "PerMinute" in message:
        return MINUTE_WAIT
    return overload_wait if any(m in message for m in OVERLOAD_MARKERS) else None


def with_retry(fn, *, tries: int = 6, base_wait: float = 30, sleep=time.sleep):
    """Call fn(); on a temporary server overload (503) wait base_wait, 2x, 4x... and retry;
    on the per-minute limit wait a minute and retry.

    Anything else (daily quota, bad key, network) is raised at once so the caller can stop cleanly."""
    for attempt in range(tries):
        try:
            return fn()
        except Exception as exc:
            wait = _retry_wait(str(exc), base_wait * 2 ** attempt)
            if attempt == tries - 1 or wait is None:
                raise
            sleep(wait)


class AIReader:
    """`client` is a google.genai.Client (or a test fake with .models.generate_content)."""

    def __init__(self, client, model: str):
        self.client = client
        self.model = model

    def _ask(self, png_bytes: bytes) -> str:
        from google.genai import types

        response = self.client.models.generate_content(
            model=self.model,
            contents=[types.Part.from_bytes(data=png_bytes, mime_type="image/png"), PROMPT],
            config=types.GenerateContentConfig(temperature=0, response_mime_type="application/json"),
        )
        return response.text

    def read(self, path: Path) -> Invoice:
        image, pages = load_first_page(path)
        buf = io.BytesIO()
        image.save(buf, format="PNG")
        for _ in range(2):  # one retry on bad JSON; API errors (quota) propagate to the pipeline
            data = parse_ai_json(self._ask(buf.getvalue()))
            if data is not None:
                return _to_invoice(data, pages)
        return Invoice(None, None, None, None, None, None, None, None, None,
                       read_ok=False, pages_total=pages)
