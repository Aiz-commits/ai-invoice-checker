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

from lang import tr  # noqa: E402

BRAND = "Invoice Robot"


def footer_links() -> list[tuple[str, str]]:
    return [(tr("Projet 1 : AI Forensic Red Flags", "Project 1: AI Forensic Red Flags"), "https://ai-forensic-red-flags.streamlit.app"),
            (tr("Projet 2 : Earnings Call Tone", "Project 2: Earnings Call Tone"), "https://earnings-call-tone.streamlit.app"),
            ("GitHub", "https://github.com/Aiz-commits/ai-invoice-checker")]


def footer_note() -> str:
    return tr("Projet portfolio d'Ilyass Aizzi. Données publiques réelles (CORD, CC BY 4.0). "
              "L'outil aide à saisir et vérifier ; un humain valide toujours les alertes.",
              "Portfolio project by Ilyass Aizzi. Real public data (CORD, CC BY 4.0). "
              "The tool helps with data entry and checking; a person always reviews the alerts.")


def status_label(status: str) -> str:
    return {"ok": "✅ OK", "warn": tr("⚠️ À vérifier", "⚠️ To check"), "error": tr("❌ Erreur", "❌ Error")}.get(status, status)


def reader_label(reader: str) -> str:
    return {"local": tr("🔒 Mode privé (IA sur cet ordinateur)", "🔒 Private mode (AI on this computer)"),
            "ai": tr("IA (Gemini)", "AI (Gemini)"), "ocr": tr("OCR simple (Tesseract)", "Basic OCR (Tesseract)")}[reader]


def _secret(name: str) -> str | None:
    value = os.getenv(name)
    if value:
        return value
    try:
        import streamlit as st
        return st.secrets.get(name)
    except Exception:
        return None


def private_only() -> bool:
    """PRIVATE_ONLY=1 (see start_private.cmd): Google is never offered, whatever keys are set."""
    return os.getenv("PRIVATE_ONLY") == "1"


def local_ai_ready() -> bool:
    from invoice_robot import config
    from invoice_robot.reader import local
    return local.local_ready(config.LOCAL_AI_URL, config.LOCAL_AI_MODEL)


def available_readers() -> list[str]:
    """Only the readers that can run here. The private one comes first, so it is the default."""
    readers = ["local"] if private_only() or local_ai_ready() else []
    if _secret("GEMINI_API_KEY") and not private_only():
        readers.append("ai")
    from invoice_robot.reader.ocr import find_tesseract
    if find_tesseract():
        readers.append("ocr")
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
    from invoice_robot import config
    if kind == "local":
        from invoice_robot.reader.local import LocalReader
        return LocalReader(config.LOCAL_AI_URL, config.LOCAL_AI_MODEL)
    if kind != "ai" or private_only():
        raise ValueError(f"reader not allowed here: {kind}")
    from google import genai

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


def field_label(field: str) -> str:
    return {"subtotal": tr("Sous-total", "Subtotal"), "tax": tr("Taxe", "Tax"), "total": "Total",
            "company": tr("Fournisseur", "Supplier"), "date": "Date"}.get(field, field)


def reader_labels() -> dict[tuple[str, str], str]:
    return {("ai", ""): tr("IA (Gemini)", "AI (Gemini)"),
            ("ocr", ""): tr("OCR simple, après correction", "Basic OCR, after its fix"),
            ("ocr", "v1"): tr("OCR simple, avant correction", "Basic OCR, before its fix")}


def accuracy_rows(runs: list[dict], dataset: str) -> list[dict]:
    """One row per reader for a dataset: AI first, then the OCR baseline after and before its fix."""
    labels = reader_labels()
    order = list(labels)
    chosen = sorted((r for r in runs if r["set"] == dataset and (r["reader"], r["version"]) in labels),
                    key=lambda r: order.index((r["reader"], r["version"])))
    return [{tr("Lecteur", "Reader"): labels[(r["reader"], r["version"])], tr("Tout juste", "All right"): r["all_fields"],
             **{field_label(f): pct for f, pct in r["per_field"].items()},
             **({tr("Fournisseur (presque pareil)", "Supplier (nearly the same)"): r["company_similar_pct"]} if "company_similar_pct" in r else {}),
             tr("Documents lus", "Documents read"): r["n"]} for r in chosen]


def field_counts(runs: list[dict], dataset: str) -> str:
    """'Total : 193 · Taxe : 90' = how many documents have a label for each field."""
    run = next((r for r in runs if r["set"] == dataset and not r["not_run"]), None)
    return " · ".join(f"{field_label(f)}{tr(' :', ':')} {n}" for f, n in (run or {}).get("field_n", {}).items())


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
