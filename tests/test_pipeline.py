from dataclasses import replace
from datetime import date
from decimal import Decimal as D
from pathlib import Path

from invoice_robot.models import Invoice
from invoice_robot.pipeline import c6_flags, process_files

TODAY = date(2026, 12, 20)
GOOD = Invoice("SARL Atlas", "F-1", date(2026, 12, 1), D("1000.00"), D("200.00"), D("1200.00"),
               None, "MAD", "MA", source_text="SARL Atlas F-1 TOTAL TTC 1 200,00")


class FakeReader:
    def __init__(self, outputs):
        self.outputs = list(outputs)

    def read(self, path):
        out = self.outputs.pop(0)
        if isinstance(out, Exception):
            raise out
        return out


def paths(n):
    return [Path(f"f{i}.pdf") for i in range(n)]


def test_clean_invoice_ok():
    [r] = process_files(paths(1), FakeReader([GOOD]), TODAY)
    assert r.status == "ok" and r.flags == [] and r.file_name == "f0.pdf"


def test_same_invoice_twice_is_duplicate():
    results = process_files(paths(2), FakeReader([GOOD, replace(GOOD)]), TODAY)
    assert results[0].status == "ok"
    assert "C3" in {f.code for f in results[1].flags} and results[1].status == "error"


def test_quota_error_mid_batch_keeps_others():
    other = replace(GOOD, invoice_number="F-2", ttc=D("1200.00"), date=date(2026, 12, 2))
    results = process_files(paths(3), FakeReader([GOOD, Exception("429 RESOURCE_EXHAUSTED"), other]), TODAY)
    assert len(results) == 3
    assert results[0].status == "ok" and results[2].status == "ok"
    failed = results[1]
    assert failed.invoice.read_ok is False
    assert any(f.code == "C6" and "lecture échouée (quota)" in f.message_fr for f in failed.flags)


def test_multipage_pdf_is_flagged():
    [r] = process_files(paths(1), FakeReader([replace(GOOD, pages_total=3)]), TODAY)
    assert any("page 1 sur 3 lue" in f.message_fr for f in r.flags) and r.status == "warn"


def test_total_not_in_text_is_c6():
    inv = replace(GOOD, source_text="SARL Atlas facture sans montant")
    assert [f.code for f in c6_flags(inv)] == ["C6"]


def test_total_found_with_other_formatting():
    for text in ("TOTAL 1200.00", "TOTAL 1.200,00", "TOTAL 1 200,00", "TOTAL 1200"):
        assert c6_flags(replace(GOOD, source_text=text)) == []


def test_failed_read_is_c6_not_c4():
    bad = Invoice(None, None, None, None, None, None, None, None, None, read_ok=False)
    [r] = process_files(paths(1), FakeReader([bad]), TODAY)
    assert [f.code for f in r.flags] == ["C6"]
