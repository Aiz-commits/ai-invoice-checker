"""Rules C1–C5. Python does every calculation; the AI never judges."""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Literal

from invoice_robot import config
from invoice_robot.models import Flag, Invoice
from invoice_robot.normalise import normalise_name


def _c1_sum(inv: Invoice) -> list[Flag]:
    if inv.ttc is None:
        return []  # C4 already reports the missing total
    if inv.ht is None or inv.tva is None:
        return [Flag("C1", "warn", "HT ou TVA absent : calcul HT + TVA = TTC non contrôlé",
                     "Net or VAT missing: net + VAT = total not checked")]
    tolerance = max(Decimal("0.02"), abs(inv.ttc) * Decimal("0.001"))
    if abs(inv.ht + inv.tva - inv.ttc) > tolerance:
        return [Flag("C1", "error",
                     f"HT + TVA ≠ TTC ({inv.ht} + {inv.tva} = {inv.ht + inv.tva}, facture : {inv.ttc})",
                     f"Net + VAT ≠ total ({inv.ht} + {inv.tva} = {inv.ht + inv.tva}, invoice: {inv.ttc})")]
    return []


def _is_moroccan(inv: Invoice) -> bool | None:
    """True / False, or None when neither the country nor the currency was read."""
    if inv.country:
        return inv.country == "MA"
    if inv.currency:
        return inv.currency.strip(" .").upper() in {"MAD", "DH", "DHS"}
    return None


def _c2_rate(inv: Invoice, today: date) -> list[Flag]:
    moroccan = _is_moroccan(inv)
    if moroccan is False or inv.ht in (None, Decimal(0)) or inv.tva is None:
        return []
    if moroccan is None:
        return [Flag("C2", "warn", "Pays et devise inconnus : taux de TVA non contrôlé",
                     "Country and currency unknown: VAT rate not checked")]
    year = (inv.date or today).year
    rates = config.vat_rates(year)
    rate = round(inv.tva / inv.ht * 100, 1)
    if any(abs(rate - r) <= Decimal("0.5") for r in rates):
        return []
    allowed = " / ".join(f"{r} %" for r in rates if r)
    return [Flag("C2", "warn", f"Taux de TVA inhabituel : {rate} % (taux marocains {year} : {allowed})",
                 f"Unusual VAT rate: {rate}% (Moroccan rates {year}: {allowed.replace(' %', '%')})")]


_NO_NUMBER = {"", "0", "na", "nil", "none", "null", "sn", "sans"}  # 'N/A', '-', 'null'... are not numbers


def _same_supplier(a: Invoice, b: Invoice) -> bool:
    na, nb = normalise_name(a.supplier), normalise_name(b.supplier)
    return bool(na) and na == nb


def _c3_duplicate(inv: Invoice, earlier: list[Invoice]) -> list[Flag]:
    for other in earlier:
        if not _same_supplier(inv, other):
            continue
        number = normalise_name(inv.invoice_number)
        same_number = number not in _NO_NUMBER and number == normalise_name(other.invoice_number)
        same_date_total = (inv.date is not None and inv.ttc is not None
                           and inv.date == other.date and inv.ttc == other.ttc)
        if same_number or same_date_total:
            return [Flag("C3", "error", "Doublon possible : même fournisseur et même numéro ou même date + montant",
                         "Possible duplicate: same supplier and same number, or same date + amount")]
    return []


def _c4_missing(inv: Invoice) -> list[Flag]:
    missing = [labels for labels, value in ((("fournisseur", "supplier"), inv.supplier), (("date", "date"), inv.date),
                                            (("TTC", "total"), inv.ttc))
               if value in (None, "")]
    if missing:
        return [Flag("C4", "warn", "Champ manquant : " + ", ".join(fr for fr, _ in missing),
                     "Missing field: " + ", ".join(en for _, en in missing))]
    return []


def _c5_date(inv: Invoice, today: date) -> list[Flag]:
    if inv.date is None:
        return []
    if inv.date > today:
        return [Flag("C5", "warn", f"Date dans le futur : {inv.date.isoformat()}",
                     f"Date in the future: {inv.date.isoformat()}")]
    if (today - inv.date).days > config.MAX_AGE_DAYS:
        return [Flag("C5", "warn", f"Facture de plus de 2 ans : {inv.date.isoformat()}",
                     f"Invoice more than 2 years old: {inv.date.isoformat()}")]
    return []


def run_checks(inv: Invoice, earlier: list[Invoice], today: date) -> list[Flag]:
    """Checks C1–C5 for one invoice. `earlier` = invoices already seen in this batch."""
    return (_c1_sum(inv) + _c2_rate(inv, today) + _c3_duplicate(inv, earlier)
            + _c4_missing(inv) + _c5_date(inv, today))


def status(flags: list[Flag]) -> Literal["ok", "warn", "error"]:
    if any(f.level == "error" for f in flags):
        return "error"
    return "warn" if flags else "ok"
