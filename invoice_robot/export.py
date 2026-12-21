"""Excel export: Factures / Alertes / Résumé."""
from __future__ import annotations

import io

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Font, PatternFill

from invoice_robot.models import Result

LEVEL_FR = {"warn": "À vérifier", "error": "Erreur"}
HEADER = ["Fichier", "Fournisseur", "N°", "Date", "HT", "TVA", "TTC", "Taux TVA", "Devise", "Statut"]
STATUS_FR = {"ok": "OK", "warn": "À vérifier", "error": "Erreur"}
FILL = {"ok": "DCFCE7", "warn": "FEF3C7", "error": "FEE2E2"}


def _num(value):
    return float(value) if value is not None else None


def _append(ws, values):
    """Add a row; text read from a document stays text, even if it starts with '=' (no Excel formulas)."""
    ws.append([ILLEGAL_CHARACTERS_RE.sub("", v) if isinstance(v, str) else v for v in values])
    for cell in ws[ws.max_row]:
        if cell.data_type == "f":
            cell.data_type = "s"


def _bold_header(ws, header):
    ws.append(header)
    for cell in ws[1]:
        cell.font = Font(bold=True)


def to_excel(results: list[Result]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Factures"
    _bold_header(ws, HEADER)
    for r in results:
        i = r.invoice
        _append(ws, [r.file_name, i.supplier, i.invoice_number, i.date, _num(i.ht), _num(i.tva), _num(i.ttc),
                   _num(i.vat_rate), i.currency, STATUS_FR.get(r.status, r.status)])
        ws.cell(ws.max_row, len(HEADER)).fill = PatternFill("solid", fgColor=FILL.get(r.status, "FFFFFF"))
        for col in (5, 6, 7):
            ws.cell(ws.max_row, col).number_format = "#,##0.00"
        ws.cell(ws.max_row, 4).number_format = "yyyy-mm-dd"

    alerts = wb.create_sheet("Alertes")
    _bold_header(alerts, ["Fichier", "Code", "Niveau", "Message"])
    for r in results:
        for f in r.flags:
            _append(alerts, [r.file_name, f.code, LEVEL_FR.get(f.level, f.level), f.message_fr])

    summary = wb.create_sheet("Résumé")
    counts = {s: sum(r.status == s for r in results) for s in ("ok", "warn", "error")}
    for label, value in (("Factures", len(results)), ("OK", counts["ok"]),
                         ("À vérifier", counts["warn"]), ("Erreurs", counts["error"])):
        summary.append([label, value])

    for sheet in (ws, alerts, summary):
        for column in sheet.columns:
            width = max(len(str(c.value or "")) for c in column)
            sheet.column_dimensions[column[0].column_letter].width = min(max(10, width + 2), 60)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
