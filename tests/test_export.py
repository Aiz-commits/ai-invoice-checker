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
    assert wb.sheetnames == ["Résumé", "Factures", "Alertes"] and wb.active.title == "Résumé"
    assert HEADER == ["Fichier", "Fournisseur", "N°", "Date", "HT", "TVA", "TTC", "Taux TVA", "Devise", "Statut"]
    assert [c.value for c in wb["Factures"][1]] == HEADER


def test_amounts_are_numbers_and_alerts_listed():
    data = to_excel([res("b.pdf", "error", [Flag("C1", "error", "HT + TVA ≠ TTC")])])
    wb = load_workbook(io.BytesIO(data))
    row = [c.value for c in wb["Factures"][2]]
    assert row[0] == "b.pdf" and isinstance(row[6], (int, float)) and row[6] == 1200.0
    assert [c.value for c in wb["Alertes"][2]][:3] == ["b.pdf", "C1", "Erreur"]


def _summary(results):
    return load_workbook(io.BytesIO(to_excel(results, today=date(2026, 12, 21))))["Résumé"]


def _texts(ws):
    return [c.value for row in ws.iter_rows() for c in row if c.value is not None]


def test_summary_counts():
    ws = _summary([res("a", "ok"), res("b", "warn"), res("c", "error"), res("d", "ok")])
    labels = [c.value for c in ws[6]]
    counts = dict(zip(labels, [c.value for c in ws[5]]))
    assert counts["Factures"] == 4 and counts["OK"] == 2 and counts["À vérifier"] == 1 and counts["Erreurs"] == 1
    assert "2 factures sur 4 à revoir" in _texts(ws) and any("21/12/2026" in str(t) for t in _texts(ws))


def test_summary_lists_what_to_review_errors_first():
    ws = _summary([res("w.pdf", "warn", [Flag("C4", "warn", "Champ manquant : date")]), res("ok.pdf", "ok"),
                   res("e.pdf", "error", [Flag("C1", "error", "HT + TVA ≠ TTC")])])
    texts = _texts(ws)
    assert texts.index("e.pdf") < texts.index("w.pdf") and "ok.pdf" not in texts
    assert "HT + TVA ≠ TTC" in texts


def test_summary_totals_count_a_duplicate_once_and_split_currencies():
    dup = res("copy.pdf", "error", [Flag("C3", "error", "Doublon")])
    eur = Result("e.pdf", Invoice("X", "9", None, D("10"), D("2"), D("12"), None, "EUR", "FR"), [], "ok")
    ws = _summary([res("a.pdf", "ok"), dup, eur])
    rows = {r[0].value: [c.value for c in r[1:5]] for r in ws.iter_rows() if r[0].value in ("MAD", "EUR")}
    assert rows == {"MAD": [1, 1000.0, 200.0, 1200.0], "EUR": [1, 10.0, 2.0, 12.0]}


def test_all_clean_batch_says_so():
    assert "Toutes les factures sont OK" in _texts(_summary([res("a", "ok")]))


def test_tables_are_filterable_frozen_and_printable():
    wb = load_workbook(io.BytesIO(to_excel([res("b.pdf", "error", [Flag("C1", "error", "x")])])))
    for name in ("Factures", "Alertes"):
        ws = wb[name]
        assert ws.auto_filter.ref and ws.freeze_panes and ws["A1"].fill.fill_type == "solid"
        assert ws.print_title_rows == "$1:$1" and ws.page_setup.fitToWidth == 1
    assert wb["Factures"]["G2"].number_format == "#,##0.00" and wb["Factures"]["H2"].value == 20
    assert wb["Factures"]["H2"].number_format == '0"%"'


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
