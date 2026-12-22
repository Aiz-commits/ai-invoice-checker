import streamlit as st

import common  # noqa: F401  (adds the project to sys.path)
from common import footer_links, footer_note, load_accuracy
from lang import tr
from style import card, footer, hero, html, stat

html(hero(tr("Automatisation comptable", "Accounting automation"), tr("Vos factures, lues et ", "Your invoices, read and "),
          tr("vérifiées", "checked"), tr(" en quelques secondes", " in seconds"),
          tr("Déposez des factures (PDF ou photo). L'IA lit les montants, Python vérifie les calculs "
             "et la TVA marocaine, et vous téléchargez un fichier Excel propre. Vous ne vérifiez que les alertes.",
             "Drop in invoices (PDF or photo). The AI reads the amounts, Python checks the math "
             "and the Moroccan VAT, and you download a clean Excel file. You only review the alerts.")))

runs = {(r["set"], r["reader"]): r for r in load_accuracy() if not r["version"]}
cord_ai = runs.get(("cord", "ai"))
c1, c2, c3 = st.columns(3)
with c1:
    total = cord_ai["per_field"].get("total") if cord_ai else None
    html(stat(f"{total} %" if total is not None else tr("En cours", "Running"),
              tr("TTC lu juste par l'IA (193 reçus publics, Indonésie)",
                 "totals read exactly right by the AI (193 public receipts, Indonesia)")))
with c2:
    html(stat("6", tr("règles de contrôle en Python", "checking rules in Python")))
with c3:
    html(stat(tr("20 % et 10 %", "20% and 10%"), tr("taux de TVA marocains 2026 vérifiés", "Moroccan VAT rates checked (2026)")))

st.subheader(tr("Comment ça marche", "How it works"))
a, b, c = st.columns(3)
with a:
    html(card(tr("1. Lire", "1. Read"),
              tr("L'IA recopie fournisseur, date, HT, TVA et TTC tels qu'imprimés. Elle ne calcule rien.",
                 "The AI copies the supplier, date, net amount, VAT and total as printed. It calculates nothing."), "👀"))
with b:
    html(card(tr("2. Vérifier", "2. Check"),
              tr("Python contrôle HT + TVA = TTC, le taux de TVA, les doublons, les champs manquants et les dates.",
                 "Python checks net + VAT = total, the VAT rate, duplicates, missing fields and dates."), "🧮"))
with c:
    html(card(tr("3. Exporter", "3. Export"),
              tr("Un Excel avec trois onglets : Résumé, Factures et Alertes, prêt pour le comptable.",
                 "An Excel file with three sheets: Summary, Invoices and Alerts, ready for the accountant."), "📊"))

st.info(tr("La précision affichée vient d'un test public réel, avec des règles fixées avant le test "
           "(voir la page Précision). Ce n'est pas un chiffre marketing.",
           "The accuracy shown comes from a real public test, with the rules set before the test "
           "(see the Accuracy page). It is not a marketing number."))
html(footer(footer_links(), footer_note()))
