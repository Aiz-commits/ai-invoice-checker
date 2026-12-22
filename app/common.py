"""Shared helpers for the app pages: paths, readers, saved results."""
from __future__ import annotations

import json
import os
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

BRAND, BRAND_SUB = "Invoice Robot", "Factures → Excel, vérifiées"
FOOTER_LINKS = [
    ("Projet 1 : AI Forensic Red Flags", "https://ai-forensic-red-flags.streamlit.app"),
    ("Projet 2 : Earnings Call Tone", "https://earnings-call-tone.streamlit.app"),
    ("GitHub", "https://github.com/Aiz-commits/ai-invoice-checker"),
]
FOOTER_NOTE = ("Projet portfolio d'Ilyass Aizzi. Données publiques réelles (CORD, CC BY 4.0). "
               "L'outil aide à saisir et vérifier ; un humain valide toujours les alertes.")
STATUS_ICON = {"ok": "✅ OK", "warn": "⚠️ À vérifier", "error": "❌ Erreur"}


def _secret(name: str) -> str | None:
    value = os.getenv(name)
    if value:
        return value
    try:
        import streamlit as st
        return st.secrets.get(name)
    except Exception:
        return None


def available_readers() -> dict[str, str]:
    """Label -> reader id, only for readers that can run here."""
    readers = {}
    if _secret("GEMINI_API_KEY"):
        readers["IA (Gemini)"] = "ai"
    from invoice_robot.reader.ocr import find_tesseract
    if find_tesseract():
        readers["OCR simple (Tesseract)"] = "ocr"
    return readers


class PatientReader:
    """Short retries in the app when Gemini is busy (the test script waits longer)."""

    def __init__(self, reader, sleep=time.sleep):
        self.reader, self.sleep = reader, sleep

    def read(self, path):
        from invoice_robot.reader.ai import with_retry
        return with_retry(lambda: self.reader.read(path), tries=3, base_wait=3, sleep=self.sleep)


def make_reader(kind: str):
    if kind == "ocr":
        from invoice_robot.reader.ocr import OCRReader
        return OCRReader()
    from google import genai

    from invoice_robot import config
    from invoice_robot.reader.ai import AIReader
    return PatientReader(AIReader(genai.Client(api_key=_secret("GEMINI_API_KEY")), config.GEMINI_MODEL))


def load_accuracy() -> list[dict]:
    out = []
    for path in sorted((ROOT / "results").glob("accuracy_*.json")):
        try:
            run = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        run["version"] = "v1" if path.stem.endswith("_v1") else ""
        out.append(run)
    return out


FIELD_FR = {"subtotal": "Sous-total", "tax": "Taxe", "total": "Total", "company": "Fournisseur", "date": "Date"}
READER_FR = {("ai", ""): "IA (Gemini)", ("ocr", ""): "OCR simple, après correction",
             ("ocr", "v1"): "OCR simple, avant correction"}


def accuracy_rows(runs: list[dict], dataset: str) -> list[dict]:
    """One row per reader for a dataset: AI first, then the OCR baseline after and before its fix."""
    order = list(READER_FR)
    chosen = sorted((r for r in runs if r["set"] == dataset and (r["reader"], r["version"]) in READER_FR),
                    key=lambda r: order.index((r["reader"], r["version"])))
    return [{"Lecteur": READER_FR[(r["reader"], r["version"])], "Tout juste": r["all_fields"],
             **{FIELD_FR.get(f, f): pct for f, pct in r["per_field"].items()},
             **({"Fournisseur (presque pareil)": r["company_similar_pct"]} if "company_similar_pct" in r else {}),
             "Documents lus": r["n"]} for r in chosen]


def field_counts(runs: list[dict], dataset: str) -> str:
    """'Total : 193 · Taxe : 90' = how many documents have a label for each field."""
    run = next((r for r in runs if r["set"] == dataset and not r["not_run"]), None)
    return " · ".join(f"{FIELD_FR.get(f, f)} : {n}" for f, n in (run or {}).get("field_n", {}).items())


def unique_names(names: list[str]) -> list[str]:
    """'a.pdf', 'a.pdf' -> 'a.pdf', 'a (2).pdf', so two uploads never share a name."""
    used: set[str] = set()
    out = []
    for name in names:
        path, new, i = Path(name), name, 2
        while new.lower() in used:  # Windows treats A.pdf and a.pdf as the same file
            new, i = f"{path.stem} ({i}){path.suffix}", i + 1
        used.add(new.lower())
        out.append(new)
    return out
