"""Run a batch of invoice files through reader -> checks -> results."""
from __future__ import annotations

import hashlib
import re
from dataclasses import replace
from datetime import date
from pathlib import Path

from invoice_robot.checks import run_checks, status
from invoice_robot.models import Flag, Invoice, Result


def _empty_invoice() -> Invoice:
    return Invoice(None, None, None, None, None, None, None, None, None, read_ok=False)


def c6_flags(inv: Invoice) -> list[Flag]:
    """C6: the reading itself is doubtful (failed, no text, or an amount that is not in the document's text)."""
    if not inv.read_ok:
        return [Flag("C6", "warn", "Lecture IA échouée : à vérifier à la main", "AI reading failed: check by hand")]
    if not (inv.source_text or "").strip():
        return [Flag("C6", "warn", "Texte du document non fourni par le lecteur : montants à vérifier",
                     "The reader gave no document text: check the amounts")]
    digits = re.sub(r"\D", "", inv.source_text)
    absent = []
    for fr, en, amount in (("HT", "net", inv.ht), ("TVA", "VAT", inv.tva), ("TTC", "total", inv.ttc)):
        if not amount:  # not read, or zero (often not printed)
            continue
        whole, cents = f"{abs(amount):.2f}".split(".")
        candidates = [whole + cents] + ([whole] if cents == "00" else [])
        if not any(c in digits for c in candidates):
            absent.append((f"{fr} {amount}", f"{en} {amount}"))
    if absent:
        return [Flag("C6", "warn", f"Montant absent du texte du document : {', '.join(fr for fr, _ in absent)}. À vérifier",
                     f"Amount not found in the document text: {', '.join(en for _, en in absent)}. To check")]
    return []


def _error_flag(exc: Exception) -> Flag:
    text = str(exc).lower()
    kind = "quota" if any(k in text for k in ("429", "resource_exhausted", "quota")) else "erreur"
    return Flag("C6", "warn", f"Fichier non lu : lecture échouée ({kind}). Réessayer plus tard ou vérifier à la main",
                f"File not read: reading failed ({'quota' if kind == 'quota' else 'error'}). Try again later or check by hand")


def _file_hash(path: Path) -> str | None:
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


def _check(inv: Invoice, seen: list[Invoice], today: date) -> list[Flag]:
    try:
        return run_checks(inv, seen, today) + c6_flags(inv)
    except (ArithmeticError, ValueError):  # absurd amounts must not stop the batch
        return [Flag("C6", "warn", "Montants illisibles : contrôles impossibles, à vérifier à la main",
                     "Amounts not readable: checks not possible, check by hand")]


def process_files(paths: list[Path], reader, today: date, names: list[str] | None = None) -> list[Result]:
    """One Result per file, in order. A failing file never stops the batch.

    `names` = names to show, when the files on disk are named differently."""
    results: list[Result] = []
    seen: list[Invoice] = []
    first_with: dict[str, Result] = {}
    daily_quota: Exception | None = None
    for path, name in zip(paths, names or [Path(p).name for p in paths], strict=True):
        key = _file_hash(path)
        if key in first_with:  # same bytes: a duplicate whatever was read, and no second AI call
            original = first_with[key]
            flag = Flag("C3", "error", f"Doublon : même fichier que {original.file_name}",
                        f"Duplicate: same file as {original.file_name}")
            results.append(Result(name, replace(original.invoice), [flag, *original.flags], "error"))
            continue
        try:
            if daily_quota:
                raise daily_quota
            inv = reader.read(path)
        except Exception as exc:  # quota, network, unreadable file
            if "PerDay" in str(exc):
                daily_quota = exc  # no point calling again today
            results.append(Result(name, _empty_invoice(), [_error_flag(exc)], "warn"))
            continue
        if not inv.read_ok:
            flags = c6_flags(inv)
        else:
            flags = _check(inv, seen, today)
            seen.append(inv)
        if inv.pages_total > 1:
            flags.append(Flag("P1", "warn", f"PDF de plusieurs pages : page 1 sur {inv.pages_total} lue",
                              f"PDF with several pages: page 1 of {inv.pages_total} read"))
        results.append(Result(name, inv, flags, status(flags)))
        if key:
            first_with[key] = results[-1]
    return results
