"""Run a batch of invoice files through reader -> checks -> results."""
from __future__ import annotations

import re
from datetime import date
from pathlib import Path

from invoice_robot.checks import run_checks, status
from invoice_robot.models import Flag, Invoice, Result


def _empty_invoice() -> Invoice:
    return Invoice(None, None, None, None, None, None, None, None, None, read_ok=False)


def c6_flags(inv: Invoice) -> list[Flag]:
    """C6: the reading itself is doubtful (failed, or the total is not in the document's text)."""
    if not inv.read_ok:
        return [Flag("C6", "warn", "Lecture IA échouée : à vérifier à la main")]
    if inv.ttc is None or not inv.source_text:
        return []
    digits = re.sub(r"\D", "", inv.source_text)
    whole, cents = f"{abs(inv.ttc):.2f}".split(".")
    candidates = [whole + cents] + ([whole] if cents == "00" else [])
    if not any(c in digits for c in candidates):
        return [Flag("C6", "warn", f"Le TTC lu ({inv.ttc}) n'apparaît pas dans le texte : à vérifier")]
    return []


def _error_flag(exc: Exception) -> Flag:
    text = str(exc).lower()
    kind = "quota" if any(k in text for k in ("429", "resource_exhausted", "quota")) else "erreur"
    return Flag("C6", "warn", f"Fichier non lu : lecture échouée ({kind}). Réessayer plus tard ou vérifier à la main")


def process_files(paths: list[Path], reader, today: date) -> list[Result]:
    """One Result per file, in order. A failing file never stops the batch."""
    results: list[Result] = []
    seen: list[Invoice] = []
    for path in paths:
        name = Path(path).name
        try:
            inv = reader.read(path)
        except Exception as exc:  # quota, network, unreadable file
            results.append(Result(name, _empty_invoice(), [_error_flag(exc)], "warn"))
            continue
        if not inv.read_ok:
            flags = c6_flags(inv)
        else:
            flags = run_checks(inv, seen, today) + c6_flags(inv)
            seen.append(inv)
        if inv.pages_total > 1:
            flags.append(Flag("P1", "warn", f"PDF de plusieurs pages : page 1 sur {inv.pages_total} lue"))
        results.append(Result(name, inv, flags, status(flags)))
    return results
