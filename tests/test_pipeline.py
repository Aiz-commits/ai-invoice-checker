from dataclasses import replace
from datetime import date
from decimal import Decimal as D
from pathlib import Path

from invoice_robot.models import Invoice
from invoice_robot.pipeline import c6_flags, process_files

TODAY = date(2026, 12, 20)
GOOD = Invoice("SARL Atlas", "F-1", date(2026, 12, 1), D("1000.00"), D("200.00"), D("1200.00"),
               None, "MAD", "MA", source_text="SARL Atlas F-1 HT 1 000,00 TVA 200,00 TOTAL TTC 1 200,00")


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
        assert c6_flags(replace(GOOD, ht=None, tva=None, source_text=text)) == []


def test_failed_read_is_c6_not_c4():
    bad = Invoice(None, None, None, None, None, None, None, None, None, read_ok=False)
    [r] = process_files(paths(1), FakeReader([bad]), TODAY)
    assert [f.code for f in r.flags] == ["C6"]


def test_no_source_text_or_invented_amounts_are_never_ok():
    assert [f.code for f in c6_flags(replace(GOOD, source_text=None))] == ["C6"]
    assert [f.code for f in c6_flags(replace(GOOD, source_text="  "))] == ["C6"]
    [flag] = c6_flags(replace(GOOD, source_text="Total 1 200,00"))
    assert "HT" in flag.message_fr and "TTC" not in flag.message_fr
    assert c6_flags(replace(GOOD, tva=D("0"), ht=D("1200"), source_text="Total 1 200,00")) == []


class CountingReader(FakeReader):
    calls = 0

    def read(self, path):
        self.calls += 1
        return super().read(path)


def test_same_file_twice_is_a_duplicate_even_when_nothing_else_was_read(tmp_path):
    a, b = tmp_path / "a.pdf", tmp_path / "b.pdf"
    a.write_bytes(b"same")
    b.write_bytes(b"same")
    reader = CountingReader([replace(GOOD, supplier=None, invoice_number=None, date=None)])
    first, second = process_files([a, b], reader, TODAY)
    assert second.status == "error" and "C3" in {f.code for f in second.flags}
    assert second.invoice.ttc == first.invoice.ttc and reader.calls == 1


def test_daily_quota_stops_calling_and_marks_the_rest():
    reader = CountingReader([GOOD, Exception("429 GenerateRequestsPerDayPerProjectPerModel-FreeTier")])
    results = process_files(paths(5), reader, TODAY)
    assert reader.calls == 2 and results[0].status == "ok"
    assert all("quota" in r.flags[0].message_fr for r in results[1:])


def test_a_crash_inside_the_checks_does_not_stop_the_batch():
    monster = replace(GOOD, invoice_number="F-9", date=None, ht=D("0.01"), tva=D("9" * 26))
    results = process_files(paths(2), FakeReader([monster, GOOD]), TODAY)
    assert len(results) == 2 and results[0].status != "ok" and results[1].status == "ok"


def test_display_names_can_differ_from_the_files_on_disk():
    assert process_files(paths(1), FakeReader([GOOD]), TODAY, names=["Facture.pdf"])[0].file_name == "Facture.pdf"


def test_tax_added_twice_by_the_ai_is_caught():
    """Seen with the small local AI: tax already included, added again. 2.50 + 0.14 = 2.64 passes C1."""
    inv = replace(GOOD, ht=D("2.50"), tva=D("0.14"), ttc=D("2.64"), country="MY",
                  source_text="SUBTOTAL 2.50 TOTAL 2.50 CASH 10.00 CHANGE 7.50 TAX INCLUDED 0.14")
    [r] = process_files(paths(1), FakeReader([inv]), TODAY)
    assert r.status == "warn" and [f.code for f in r.flags] == ["C6"] and "2.64" in r.flags[0].message_en
