"""The data that flows through the robot."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Literal


@dataclass
class Invoice:
    supplier: str | None
    invoice_number: str | None
    date: date | None
    ht: Decimal | None        # amount before tax
    tva: Decimal | None       # VAT amount
    ttc: Decimal | None       # total including tax
    vat_rate: Decimal | None
    currency: str | None
    country: str | None       # 2-letter code, e.g. "MA"
    source_text: str | None = None
    read_ok: bool = True
    pages_total: int = 1


@dataclass
class Flag:
    code: str                          # C1..C6, or P1 for page info
    level: Literal["warn", "error"]
    message_fr: str
    message_en: str = ""

    def message(self, lang: str = "fr") -> str:
        return self.message_en if lang == "en" and self.message_en else self.message_fr


@dataclass
class Result:
    file_name: str
    invoice: Invoice
    flags: list[Flag]
    status: str                        # "ok" | "warn" | "error"
