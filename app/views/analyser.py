import tempfile
from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

import common  # noqa: F401
from common import available_readers, local_ai_ready, make_reader, reader_label, status_label, unique_names
from lang import current, tr
from style import html, page_header, stat

from invoice_robot.export import to_excel
from invoice_robot.pipeline import process_files

page_header(tr("Analyser des factures", "Check invoices"),
            tr("PDF, JPG ou PNG. L'application supprime les fichiers après l'analyse.",
               "PDF, JPG or PNG. The app deletes the files after reading them."))

MAX_FILES = 20

saved = st.session_state.get("reader")
readers = available_readers()
if saved == "local" and "local" not in readers:
    readers.insert(0, "local")  # keep the choice: private mode must never turn into Google by itself
if not readers:
    st.warning(tr("Mode démo : aucun lecteur n'est configuré ici (pas de clé IA ni de Tesseract). "
                  "Lancez l'app en local avec une clé Gemini gratuite dans le fichier .env pour analyser vos factures.",
                  "Demo mode: no reader is set up here (no AI key and no Tesseract). "
                  "Run the app on your computer with a free Gemini key in the .env file to check your invoices."))
    st.stop()

reader = st.radio(tr("Lecteur", "Reader"), readers, index=readers.index(saved) if saved in readers else 0,
                  format_func=reader_label, horizontal=True, key=f"reader_{current()}")  # one widget per language: its labels change
st.session_state["reader"] = reader
if reader == "local" and not local_ai_ready():
    st.error(tr("Mode privé : l'IA locale ne répond pas. Ouvrez Magnitude, attendez que le modèle soit prêt, "
                "puis rechargez cette page. Rien n'a été envoyé.",
                "Private mode: the local AI is not answering. Open Magnitude, wait until the model is ready, "
                "then reload this page. Nothing was sent."))
    st.stop()
if reader == "local":
    st.success(tr("🔒 Mode privé : une IA lit les factures sur l'ordinateur qui fait tourner cette application. "
                  "Elles ne sont envoyées à aucun service en ligne. Environ 10 secondes par reçu.",
                  "🔒 Private mode: an AI reads the invoices on the computer that runs this app. "
                  "They are not sent to any online service. About 10 seconds per receipt."))
if reader == "ai":
    st.warning(tr("Avec l'IA, l'image de chaque facture est envoyée à Google (Gemini, offre gratuite), qui peut s'en servir "
                  "pour améliorer ses produits. N'envoyez pas de facture confidentielle sans accord écrit.",
                  "With the AI, the image of each invoice is sent to Google (Gemini, free plan), which may use it "
                  "to improve its products. Do not send a confidential invoice without written permission."))
    if "local" not in readers:
        st.caption(tr("Mode privé : installez l'application sur votre ordinateur avec une IA locale (Magnitude), "
                      "et vos factures n'en sortent pas. Voir le README sur GitHub.",
                      "Private mode: install the app on your own computer with a local AI (Magnitude), "
                      "and your invoices never leave it. See the README on GitHub."))
files = st.file_uploader(tr("Déposer vos factures", "Drop your invoices here"), type=["pdf", "jpg", "jpeg", "png"],
                         accept_multiple_files=True, key="files")

if files and len(files) > MAX_FILES:
    st.error(tr(f"Maximum {MAX_FILES} fichiers à la fois : retirez-en {len(files) - MAX_FILES}.",
                f"Maximum {MAX_FILES} files at a time: remove {len(files) - MAX_FILES}."))
    st.stop()

if files and st.button(tr("Analyser", "Check"), type="primary", key="run"):
    with tempfile.TemporaryDirectory() as tmp:
        paths = []
        names = unique_names([Path(f.name).name for f in files])
        for i, (f, name) in enumerate(zip(files, names)):
            p = Path(tmp) / f"{i:03d}{Path(name).suffix.lower()}"  # never the visitor's file name on disk
            p.write_bytes(f.getvalue())
            paths.append(p)
        with st.spinner(tr(f"Lecture de {len(paths)} facture(s)…", f"Reading {len(paths)} invoice(s)…")):
            results = process_files(paths, make_reader(reader), date.today(), names)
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
for col, (value, lab) in zip(cols, [(len(results), tr("factures", "invoices")), (counts["ok"], "✅ OK"),
                                     (counts["warn"], tr("⚠️ à vérifier", "⚠️ to check")), (counts["error"], tr("❌ erreurs", "❌ errors"))]):
    with col:
        html(stat(str(value), lab))

if any("quota" in f.message_fr for r in results for f in r.flags):
    st.error(tr("Le quota gratuit de l'IA est atteint pour certains fichiers. Ils sont marqués : relancez-les plus tard.",
                "The free AI limit was reached for some files. They are marked: try them again later."))

def _blank(value):
    """Empty cell instead of 'None' / 'NULL' for fields the reader did not find."""
    return "" if value is None else value


table = pd.DataFrame([{
    tr("Fichier", "File"): r.file_name, tr("Fournisseur", "Supplier"): _blank(r.invoice.supplier), tr("N°", "No."): _blank(r.invoice.invoice_number),
    "Date": _blank(r.invoice.date), tr("HT", "Net"): _blank(r.invoice.ht), tr("TVA", "VAT"): _blank(r.invoice.tva),
    tr("TTC", "Total"): _blank(r.invoice.ttc),
    tr("Statut", "Status"): status_label(r.status),
    tr("Alertes", "Alerts"): " · ".join(f.message(current()) for f in r.flags),
} for r in results])
st.dataframe(table, width="stretch", hide_index=True)

st.download_button(tr("Télécharger Excel", "Download Excel"), to_excel(results, lang=current()),
                   file_name=tr("factures_verifiees.xlsx", "checked_invoices.xlsx"),
                   mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", type="primary")

st.subheader(tr("Détail d'une facture", "One invoice in detail"))
choice = st.selectbox(tr("Facture", "Invoice"), [r.file_name for r in results], key="chosen")
chosen = next(r for r in results if r.file_name == choice)
left, right = st.columns([3, 2])
with left:
    img = st.session_state.get("images", {}).get(choice)
    if img is not None:
        st.image(img, width="stretch")
with right:
    inv = chosen.invoice
    st.write({tr("Fournisseur", "Supplier"): _blank(inv.supplier), tr("N°", "No."): _blank(inv.invoice_number), "Date": str(_blank(inv.date)),
              tr("HT", "Net"): str(_blank(inv.ht)), tr("TVA", "VAT"): str(_blank(inv.tva)), tr("TTC", "Total"): str(_blank(inv.ttc)),
              tr("Devise", "Currency"): _blank(inv.currency), tr("Pays", "Country"): _blank(inv.country)})
    for f in chosen.flags:
        (st.error if f.level == "error" else st.warning)(f"{f.code}{tr(' :', ':')} {f.message(current())}")
    if not chosen.flags:
        st.success(tr("Aucune alerte.", "No alerts."))
