"""Shared helpers for the app pages: paths, readers, saved results."""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

BRAND, BRAND_SUB = "Invoice Robot", "Factures → Excel, vérifiées"
FOOTER_LINKS = [
    ("Projet 1 : AI Forensic Red Flags", "https://ai-forensic-red-flags.streamlit.app"),
    ("Projet 2 : Earnings Call Tone", "https://earnings-call-tone.streamlit.app"),
    ("GitHub", "https://github.com/Aiz-commits"),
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


def make_reader(kind: str):
    if kind == "ocr":
        from invoice_robot.reader.ocr import OCRReader
        return OCRReader()
    from google import genai

    from invoice_robot import config
    from invoice_robot.reader.ai import AIReader
    return AIReader(genai.Client(api_key=_secret("GEMINI_API_KEY")), config.GEMINI_MODEL)


def load_accuracy() -> list[dict]:
    out = []
    for path in sorted((ROOT / "results").glob("accuracy_*.json")):
        try:
            out.append(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError):
            continue
    return out
