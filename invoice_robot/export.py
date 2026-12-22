"""Excel export: Résumé (for a manager), Factures (one line per file), Alertes (one line per problem)."""
from __future__ import annotations

import io
from datetime import date

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.page import PageMargins

from invoice_robot.models import Result

LEVEL_FR = {"warn": "À vérifier", "error": "Erreur"}
HEADER = ["Fichier", "Fournisseur", "N°", "Date", "HT", "TVA", "TTC", "Taux TVA", "Devise", "Statut"]
STATUS_FR = {"ok": "OK", "warn": "À vérifier", "error": "Erreur"}
FILL = {"ok": "DCFCE7", "warn": "FEF3C7", "error": "FEE2E2"}
TEXT = {"ok": "166534", "warn": "92400E", "error": "991B1B"}
INK, MUTED, BLUE, PALE, LINE = "0F172A", "64748B", "1D4ED8", "F1F5F9", "E2E8F0"
MONEY = "#,##0.00"
ENGLISH = {
    "Résumé": "Summary", "Factures": "Invoices", "Alertes": "Alerts", "Fichier": "File", "Fournisseur": "Supplier",
    "N°": "No.", "HT": "Net", "TVA": "VAT", "TTC": "Total", "Taux TVA": "VAT rate", "Devise": "Currency",
    "Statut": "Status", "Niveau": "Level", "Problème": "Problem", "À vérifier": "To check", "Erreur": "Error",
    "Erreurs": "Errors", "Devise inconnue": "Unknown currency", "Contrôle des factures": "Invoice check",
    "Aucune facture analysée": "No invoices checked", "Toutes les factures sont OK": "All invoices are OK",
    "Montants lus, par devise": "Amounts read, by currency", "À revoir en priorité": "Review first",
    "Doublons comptés une seule fois. Les montants des factures à revoir sont inclus.":
        "Duplicates are counted once. Amounts of invoices to review are included.",
}


def _t(text: str, lang: str) -> str:
    return ENGLISH.get(text, text) if lang == "en" else text


THIN = Side(style="thin", color=LINE)


def _num(value):
    return float(value) if value is not None else None


def _put(ws, row, col, value, *, bold=False, color=INK, size=11, fill=None, align=None, wrap=False, fmt=None):
    """Write one styled cell; text read from a document stays text, even if it starts with '=' (no Excel formulas)."""
    cell = ws.cell(row, col, ILLEGAL_CHARACTERS_RE.sub("", value) if isinstance(value, str) else value)
    if cell.data_type == "f":
        cell.data_type = "s"
    cell.font = Font(name="Calibri", size=size, bold=bold, color=color)
    cell.alignment = Alignment(horizontal=align, vertical="center", wrap_text=wrap)
    if fill:
        cell.fill = PatternFill("solid", fgColor=fill)
    if fmt:
        cell.number_format = fmt
    return cell


def _status(ws, row, col, key, text):
    _put(ws, row, col, text, bold=True, color=TEXT.get(key, INK), fill=FILL.get(key), align="center")


def _header(ws, row, names, lang, right=(), center=()):
    for col, name in enumerate(names, 1):
        _put(ws, row, col, _t(name, lang), bold=True, color="FFFFFF", fill=INK, 
             align="right" if name in right else "center" if name in center else None, wrap=True)
    ws.row_dimensions[row].height = 26


def _underline(ws, row, cols):
    for col in range(1, cols + 1):
        ws.cell(row, col).border = Border(bottom=THIN)


def _page(ws, color, title_row=None):
    """No grid, one page wide, landscape A4, header repeated on every printed page."""
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = color
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.orientation, ws.page_setup.paperSize = "landscape", ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.page_margins = PageMargins(left=0.4, right=0.4, top=0.5, bottom=0.6)
    ws.oddFooter.left.text = "Invoice Robot"
    ws.oddFooter.right.text = "Page &P / &N"
    if title_row:
        ws.print_title_rows = f"{title_row}:{title_row}"


def _finish_table(ws, cols, limits):
    """Filters, frozen header and widths that fit the content (limits = narrowest, widest)."""
    ws.auto_filter.ref = f"A1:{get_column_letter(cols)}{max(ws.max_row, 1)}"
    for col, (low, high) in enumerate(limits, 1):
        longest = max((len(str(ws.cell(r, col).value or "")) for r in range(1, ws.max_row + 1)), default=0)
        ws.column_dimensions[get_column_letter(col)].width = min(max(low, longest + 3), high)


def _invoices(ws, results, lang):
    _header(ws, 1, HEADER, lang, right=("HT", "TVA", "TTC", "Taux TVA"), center=("Date", "Devise", "Statut"))
    for row, r in enumerate(results, 2):
        i = r.invoice
        _put(ws, row, 1, r.file_name, wrap=True)
        _put(ws, row, 2, i.supplier, bold=True, wrap=True)
        _put(ws, row, 3, i.invoice_number)
        _put(ws, row, 4, i.date, align="center", fmt="dd/mm/yyyy")
        for col, amount in ((5, i.ht), (6, i.tva), (7, i.ttc)):
            _put(ws, row, col, _num(amount), bold=col == 7, align="right", fmt=MONEY)
        rate = _num(i.vat_rate)
        _put(ws, row, 8, rate, align="right", fmt='0"%"' if rate is None or rate == int(rate) else '0.0#"%"')
        _put(ws, row, 9, i.currency, align="center")
        _underline(ws, row, len(HEADER))
        _status(ws, row, 10, r.status, _t(STATUS_FR.get(r.status, r.status), lang))
        ws.row_dimensions[row].height = 32 if max(len(r.file_name), len(i.supplier or "")) > 34 else 21
    ws.freeze_panes = "B2"
    _finish_table(ws, len(HEADER), [(18, 36), (20, 36), (12, 24), (13, 13), (14, 20), (14, 20), (14, 20), (13, 13), (11, 18), (15, 15)])
    _page(ws, BLUE, 1)


def _alerts(ws, results, lang):
    _header(ws, 1, ["Fichier", "Code", "Niveau", "Message"], lang, center=("Code", "Niveau"))
    row = 1
    for r in results:
        for f in r.flags:
            row += 1
            _put(ws, row, 1, r.file_name, wrap=True)
            _put(ws, row, 2, f.code, color=MUTED, align="center")
            _put(ws, row, 4, f.message(lang), wrap=True)
            _underline(ws, row, 4)
            _status(ws, row, 3, f.level, _t(LEVEL_FR.get(f.level, f.level), lang))
            ws.row_dimensions[row].height = 21 + 15 * (len(f.message(lang)) // 85)
    ws.freeze_panes = "A2"
    _finish_table(ws, 4, [(18, 36), (9, 9), (14, 14), (40, 90)])
    _page(ws, "D97706", 1)


def _totals(results):
    """{currency: [invoices, HT, TVA, TTC]}; a duplicate is counted once, an amount that was not read counts as 0."""
    totals: dict[str, list] = {}
    for r in results:
        i = r.invoice
        if any(f.code == "C3" for f in r.flags) or i.ttc is None:
            continue
        line = totals.setdefault(i.currency or "Devise inconnue", [0, 0, 0, 0])
        line[0] += 1
        for k, amount in enumerate((i.ht, i.tva, i.ttc), 1):
            line[k] += amount or 0
    return totals


def _summary(ws, results, today, lang):
    n = {s: sum(r.status == s for r in results) for s in ("ok", "warn", "error")}
    review = len(results) - n["ok"]
    _put(ws, 1, 1, _t("Contrôle des factures", lang), bold=True, size=20)
    _put(ws, 2, 1, f"Report of {today:%d/%m/%Y}. The AI or the OCR reads the amounts, Python checks them." if lang == "en"
         else f"Rapport du {today:%d/%m/%Y}. L'IA ou l'OCR lit les montants, Python les contrôle.", color=MUTED)
    headline = ("Aucune facture analysée" if not results else "Toutes les factures sont OK" if not review
                else f"{review} of {len(results)} invoice{'s' if len(results) > 1 else ''} to review" if lang == "en"
                else f"{review} facture{'s' if review > 1 else ''} sur {len(results)} à revoir")
    _put(ws, 3, 1, _t(headline, lang), bold=True, size=14, color=TEXT["error"] if n["error"] else TEXT["warn"] if review else TEXT["ok"])

    cards = (("Factures", len(results), "ink"), ("OK", n["ok"], "ok"), ("À vérifier", n["warn"], "warn"), ("Erreurs", n["error"], "error"))
    for col, (label, value, key) in enumerate(cards, 1):
        _put(ws, 5, col, value, bold=True, size=22, color=TEXT.get(key, INK), fill=FILL.get(key, PALE), align="center")
        _put(ws, 6, col, _t(label, lang), color=TEXT.get(key, MUTED), fill=FILL.get(key, PALE), align="center")

    row = 8
    _put(ws, row, 1, _t("Montants lus, par devise", lang), bold=True, size=13)
    _header(ws, row + 1, ["Devise", "Factures", "HT", "TVA", "TTC"], lang, right=("Factures", "HT", "TVA", "TTC"))
    row += 2
    for currency, line in _totals(results).items():
        _put(ws, row, 1, _t(currency, lang), bold=True)
        _put(ws, row, 2, line[0], align="right")
        for col, amount in enumerate(line[1:], 3):
            _put(ws, row, col, float(amount), bold=col == 5, align="right", fmt=MONEY)
        _underline(ws, row, 5)
        ws.row_dimensions[row].height = 21
        row += 1
    _put(ws, row, 1, _t("Doublons comptés une seule fois. Les montants des factures à revoir sont inclus.", lang), color=MUTED, size=9)

    to_review = sorted((r for r in results if r.status != "ok"), key=lambda r: r.status != "error")
    if to_review:
        row += 2
        _put(ws, row, 1, _t("À revoir en priorité", lang), bold=True, size=13)
        row += 1
        _header(ws, row, ["Fichier", "Statut", "Problème", "", ""], lang, center=("Statut",))
        ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=5)
        for r in to_review:
            row += 1
            worst = sorted(r.flags, key=lambda f: f.level != "error")
            message = worst[0].message(lang) if worst else ""
            if len(worst) > 1:
                message += f" (+{len(worst) - 1} more)" if lang == "en" else f" (+{len(worst) - 1} autre{'s' if len(worst) > 2 else ''})"
            _put(ws, row, 1, r.file_name, wrap=True)
            _put(ws, row, 3, message, wrap=True)
            ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=5)
            _underline(ws, row, 5)
            _status(ws, row, 2, r.status, _t(STATUS_FR.get(r.status, r.status), lang))
            ws.row_dimensions[row].height = 21 + 15 * max(len(message) // 72, len(r.file_name) // 26)

    for col, width in enumerate((26, 22, 22, 22, 22), 1):
        ws.column_dimensions[get_column_letter(col)].width = width
    for number, height in ((1, 32), (2, 18), (3, 26), (5, 36), (6, 20), (8, 24)):
        ws.row_dimensions[number].height = height
    _page(ws, INK)


def to_excel(results: list[Result], today: date | None = None, lang: str = "fr") -> bytes:
    wb = Workbook()
    wb.active.title = _t("Résumé", lang)
    _summary(wb.active, results, today or date.today(), lang)
    _invoices(wb.create_sheet(_t("Factures", lang)), results, lang)
    _alerts(wb.create_sheet(_t("Alertes", lang)), results, lang)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
