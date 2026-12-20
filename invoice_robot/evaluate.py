"""Score reader output against dataset labels, using the rules in docs/prereg.md."""
from __future__ import annotations

import difflib
import json
from dataclasses import asdict
from datetime import date
from decimal import Decimal

from invoice_robot.datasets import Sample
from invoice_robot.models import Invoice
from invoice_robot.normalise import normalise_name, parse_amount, parse_date

FIELD_TO_ATTR = {"subtotal": "ht", "tax": "tva", "total": "ttc", "company": "supplier", "date": "date"}
AMOUNTS = {"subtotal", "tax", "total"}


def _right(field: str, label: str, inv: Invoice) -> bool:
    pred = getattr(inv, FIELD_TO_ATTR[field])
    if field in AMOUNTS:
        want = parse_amount(label)
        return want is not None and pred == want
    if field == "date":
        want = parse_date(label)
        return want is not None and pred == want
    return bool(normalise_name(label)) and normalise_name(pred) == normalise_name(label)


def score(preds: dict[str, Invoice], samples: list[Sample], fields: list[str]) -> dict:
    field_n = {f: 0 for f in fields}
    field_right = {f: 0 for f in fields}
    all_n = all_right = read_failed = not_run = 0
    sim_n = sim_right = 0
    for sample in samples:
        inv = preds.get(sample.id)
        if inv is None:
            not_run += 1
            continue
        if not inv.read_ok:
            read_failed += 1
        scored = [f for f in fields if f in sample.labels]
        if not scored:
            continue
        doc_ok = True
        for f in scored:
            ok = inv.read_ok and _right(f, sample.labels[f], inv)
            field_n[f] += 1
            field_right[f] += ok
            doc_ok &= ok
            if f == "company":
                sim_n += 1
                ratio = difflib.SequenceMatcher(None, normalise_name(inv.supplier),
                                                normalise_name(sample.labels[f])).ratio()
                sim_right += inv.read_ok and ratio >= 0.9
        all_n += 1
        all_right += doc_ok

    def pct(a: int, b: int) -> float | None:
        return round(100 * a / b, 1) if b else None

    result = {
        "n": len(samples) - not_run,
        "not_run": not_run,
        "read_failed": read_failed,
        "field_n": field_n,
        "per_field": {f: pct(field_right[f], field_n[f]) for f in fields},
        "all_fields": pct(all_right, all_n),
    }
    if "company" in fields:
        result["company_similar_pct"] = pct(sim_right, sim_n)
    return result


def invoice_to_json(inv: Invoice) -> str:
    d = asdict(inv)
    for k, v in d.items():
        if isinstance(v, (Decimal, date)):
            d[k] = str(v)
    return json.dumps(d, ensure_ascii=False)


def invoice_from_json(text: str) -> Invoice:
    d = json.loads(text)
    for k in ("ht", "tva", "ttc", "vat_rate"):
        d[k] = Decimal(d[k]) if d[k] is not None else None
    d["date"] = date.fromisoformat(d["date"]) if d["date"] else None
    return Invoice(**d)
