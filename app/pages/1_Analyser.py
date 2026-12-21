import tempfile
from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

import common  # noqa: F401
from common import BRAND, BRAND_SUB, STATUS_ICON, available_readers, make_reader, unique_names
from style import apply_style, html, page_header, stat

from invoice_robot.export import to_excel
from invoice_robot.pipeline import process_files

st.set_page_config(page_title="Analyser — Invoice Robot", page_icon="🧾", layout="wide")
apply_style(BRAND, BRAND_SUB)
page_header("Analyser des factures", "PDF, JPG ou PNG. L'application supprime les fichiers après l'analyse.")

MAX_FILES = 20

readers = available_readers()
if not readers:
    st.warning("Mode démo : aucun lecteur n'est configuré ici (pas de clé IA ni de Tesseract). "
               "Lancez l'app en local avec une clé Gemini gratuite dans le fichier .env pour analyser vos factures.")
    st.stop()

label = st.radio("Lecteur", list(readers), horizontal=True)
if readers[label] == "ai":
    st.warning("Avec l'IA, l'image de chaque facture est envoyée à Google (Gemini, offre gratuite), qui peut s'en servir "
               "pour améliorer ses produits. N'envoyez pas de facture confidentielle sans accord écrit.")
files = st.file_uploader("Déposer vos factures", type=["pdf", "jpg", "jpeg", "png"], accept_multiple_files=True)

if files and len(files) > MAX_FILES:
    st.error(f"Maximum {MAX_FILES} fichiers à la fois : retirez-en {len(files) - MAX_FILES}.")
    st.stop()

if files and st.button("Analyser", type="primary"):
    with tempfile.TemporaryDirectory() as tmp:
        paths = []
        names = unique_names([Path(f.name).name for f in files])
        for i, (f, name) in enumerate(zip(files, names)):
            p = Path(tmp) / f"{i:03d}{Path(name).suffix.lower()}"  # never the visitor's file name on disk
            p.write_bytes(f.getvalue())
            paths.append(p)
        with st.spinner(f"Lecture de {len(paths)} facture(s)…"):
            results = process_files(paths, make_reader(readers[label]), date.today(), names)
        images = {}
        from invoice_robot.reader.images import load_first_page
        for p, r in zip(paths, results):
            try:
                images[r.file_name] = load_first_page(p)[0]
                images[r.file_name].thumbnail((1200, 1200))  # keep a small preview, not the full photo
            except Exception:
                pass
    st.session_state["results"] = results
    st.session_state["images"] = images

results = st.session_state.get("results")
if not results:
    st.stop()

counts = {s: sum(r.status == s for r in results) for s in ("ok", "warn", "error")}
cols = st.columns(4)
for col, (value, lab) in zip(cols, [(len(results), "factures"), (counts["ok"], "✅ OK"),
                                     (counts["warn"], "⚠️ à vérifier"), (counts["error"], "❌ erreurs")]):
    with col:
        html(stat(str(value), lab))

if any("quota" in f.message_fr for r in results for f in r.flags):
    st.error("Le quota gratuit de l'IA est atteint pour certains fichiers. Ils sont marqués : relancez-les plus tard.")

def _blank(value):
    """Empty cell instead of 'None' / 'NULL' for fields the reader did not find."""
    return "" if value is None else value


table = pd.DataFrame([{
    "Fichier": r.file_name, "Fournisseur": _blank(r.invoice.supplier), "N°": _blank(r.invoice.invoice_number),
    "Date": _blank(r.invoice.date), "HT": _blank(r.invoice.ht), "TVA": _blank(r.invoice.tva),
    "TTC": _blank(r.invoice.ttc),
    "Statut": STATUS_ICON.get(r.status, r.status),
    "Alertes": " · ".join(f.message_fr for f in r.flags),
} for r in results])
st.dataframe(table, width="stretch", hide_index=True)

st.download_button("Télécharger Excel", to_excel(results), file_name="factures_verifiees.xlsx",
                   mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", type="primary")

st.subheader("Détail d'une facture")
choice = st.selectbox("Facture", [r.file_name for r in results])
chosen = next(r for r in results if r.file_name == choice)
left, right = st.columns([3, 2])
with left:
    img = st.session_state.get("images", {}).get(choice)
    if img is not None:
        st.image(img, width="stretch")
with right:
    inv = chosen.invoice
    st.write({"Fournisseur": _blank(inv.supplier), "N°": _blank(inv.invoice_number), "Date": str(_blank(inv.date)),
              "HT": str(_blank(inv.ht)), "TVA": str(_blank(inv.tva)), "TTC": str(_blank(inv.ttc)),
              "Devise": _blank(inv.currency), "Pays": _blank(inv.country)})
    for f in chosen.flags:
        (st.error if f.level == "error" else st.warning)(f"{f.code} : {f.message_fr}")
    if not chosen.flags:
        st.success("Aucune alerte.")
