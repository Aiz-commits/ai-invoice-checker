import streamlit as st

import common  # noqa: F401  (adds the project to sys.path)
from common import BRAND, BRAND_SUB, FOOTER_LINKS, FOOTER_NOTE, load_accuracy
from style import apply_style, card, footer, hero, html, stat

st.set_page_config(page_title="Invoice Robot", page_icon="🧾", layout="wide")
apply_style(BRAND, BRAND_SUB)

html(hero("Automatisation comptable", "Vos factures, lues et ", "vérifiées", " en quelques secondes",
          "Déposez des factures (PDF ou photo). L'IA lit les montants, Python vérifie les calculs "
          "et la TVA marocaine, et vous téléchargez un fichier Excel propre. Vous ne vérifiez que les alertes."))

runs = {(r["set"], r["reader"]): r for r in load_accuracy() if not r["version"]}
cord_ai = runs.get(("cord", "ai"))
c1, c2, c3 = st.columns(3)
with c1:
    total = cord_ai["per_field"].get("total") if cord_ai else None
    html(stat(f"{total} %" if total is not None else "En cours", "TTC lu juste par l'IA (193 reçus publics, Indonésie)"))
with c2:
    html(stat("6", "règles de contrôle en Python"))
with c3:
    html(stat("20 % et 10 %", "taux de TVA marocains 2026 vérifiés"))

st.subheader("Comment ça marche")
a, b, c = st.columns(3)
with a:
    html(card("1. Lire", "L'IA recopie fournisseur, date, HT, TVA et TTC tels qu'imprimés. Elle ne calcule rien.", "👀"))
with b:
    html(card("2. Vérifier", "Python contrôle HT + TVA = TTC, le taux de TVA, les doublons, les champs manquants et les dates.", "🧮"))
with c:
    html(card("3. Exporter", "Un Excel avec trois onglets : Résumé, Factures et Alertes, prêt pour le comptable.", "📊"))

st.info("La précision affichée vient d'un test public réel, avec des règles fixées avant le test "
        "(voir la page Précision). Ce n'est pas un chiffre marketing.")
html(footer(FOOTER_LINKS, FOOTER_NOTE))
