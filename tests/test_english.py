import ast
import io
import re
from datetime import date
from decimal import Decimal as D
from pathlib import Path

from openpyxl import load_workbook

from invoice_robot.checks import run_checks, status
from invoice_robot.export import to_excel
from invoice_robot.models import Invoice, Result

ROOT = Path(__file__).resolve().parent.parent


def test_every_alert_has_an_english_text():
    for name in ("checks", "pipeline"):
        tree = ast.parse((ROOT / "invoice_robot" / f"{name}.py").read_text(encoding="utf-8"))
        calls = [c for c in ast.walk(tree) if isinstance(c, ast.Call) and getattr(c.func, "id", "") == "Flag"]
        assert calls and all(len(c.args) == 4 for c in calls), name


def test_english_excel_has_no_french_left():
    bad = Invoice(None, "1", date(2020, 1, 1), D("1000"), D("90"), D("1250"), None, "MAD", "MA")
    unknown = Invoice("Atlas", "2", date(2026, 12, 1), None, D("1"), D("2"), None, None, None)
    results = []
    for name, inv in (("a.pdf", bad), ("b.pdf", unknown)):
        flags = run_checks(inv, [], date(2026, 12, 22))
        results.append(Result(name, inv, flags, status(flags)))
    wb = load_workbook(io.BytesIO(to_excel(results, date(2026, 12, 22), lang="en")))
    assert wb.sheetnames == ["Summary", "Invoices", "Alerts"]
    text = " ".join(str(c.value) for ws in wb for row in ws.iter_rows() for c in row if c.value is not None)
    assert not re.search(r"[éèêàùÀ]|\b(HT|TVA|TTC|facture\w*|fichier|devise|statut)\b", text, re.I), text
    assert "2 of 2 invoices to review" in text and "Unusual VAT rate: 9.0% (Moroccan rates 2020:" in text
