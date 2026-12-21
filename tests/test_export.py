import io
from datetime import date
from decimal import Decimal as D

from openpyxl import load_workbook

from invoice_robot.export import HEADER, to_excel
from invoice_robot.models import Flag, Invoice, Result


def res(name, st, flags=()):
    inv = Invoice("SARL Atlas", "F-1", date(2026, 12, 1), D("1000.00"), D("200.00"), D("1200.00"),
                  D("20"), "MAD", "MA")
    return Result(name, inv, list(flags), st)


def test_workbook_sheets_and_header():
    data = to_excel([res("a.pdf", "ok"), res("b.pdf", "error", [Flag("C1", "error", "HT + TVA ≠ TTC")])])
    wb = load_workbook(io.BytesIO(data))
    assert wb.sheetnames == ["Factures", "Alertes", "Résumé"]
    assert HEADER == ["Fichier", "Fournisseur", "N°", "Date", "HT", "TVA", "TTC", "Taux TVA", "Devise", "Statut"]
    assert [c.value for c in wb["Factures"][1]] == HEADER


def test_amounts_are_numbers_and_alerts_listed():
    data = to_excel([res("b.pdf", "error", [Flag("C1", "error", "HT + TVA ≠ TTC")])])
    wb = load_workbook(io.BytesIO(data))
    row = [c.value for c in wb["Factures"][2]]
    assert row[0] == "b.pdf" and isinstance(row[6], (int, float)) and row[6] == 1200.0
    assert [c.value for c in wb["Alertes"][2]][:3] == ["b.pdf", "C1", "Erreur"]


def test_summary_counts():
    data = to_excel([res("a", "ok"), res("b", "warn"), res("c", "error"), res("d", "ok")])
    summary = {r[0].value: r[1].value for r in load_workbook(io.BytesIO(data))["Résumé"].iter_rows()}
    assert summary["Factures"] == 4 and summary["OK"] == 2 and summary["À vérifier"] == 1 and summary["Erreurs"] == 1


def test_alert_level_is_french_in_excel():
    import io
    from openpyxl import load_workbook

    from invoice_robot.export import to_excel
    from invoice_robot.models import Flag, Invoice, Result
    inv = Invoice(supplier="A", invoice_number=None, date=None, ht=None, tva=None, ttc=None,
                  vat_rate=None, currency=None, country=None)
    res = [Result("a.png", inv, [Flag("C4", "warn", "Champ manquant : date"), Flag("C1", "error", "x")], "error")]
    ws = load_workbook(io.BytesIO(to_excel(res)))["Alertes"]
    assert [ws.cell(2, 3).value, ws.cell(3, 3).value] == ["À vérifier", "Erreur"]


def test_text_starting_with_equals_is_never_a_formula():
    import io

    from openpyxl import load_workbook

    from invoice_robot.export import to_excel
    from invoice_robot.models import Flag, Invoice, Result
    inv = Invoice('=HYPERLINK("http://x","y")', "=1+1", None, None, None, None, None, None, None)
    wb = load_workbook(io.BytesIO(to_excel([Result("=a.pdf", inv, [Flag("C4", "warn", "=2+2")], "warn")])))
    assert [c.data_type for c in wb["Factures"][2][:3]] == ["s", "s", "s"]
    assert wb["Factures"]["B2"].value == '=HYPERLINK("http://x","y")'
    assert wb["Alertes"]["D2"].data_type == "s"


def test_control_characters_do_not_block_the_excel():
    from invoice_robot.export import to_excel
    from invoice_robot.models import Invoice, Result
    assert to_excel([Result("a.pdf", Invoice("Atlas\x02 SARL", None, None, None, None, None, None, None, None), [], "ok")])
