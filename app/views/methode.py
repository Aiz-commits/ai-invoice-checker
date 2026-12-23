import pandas as pd
import streamlit as st

import common  # noqa: F401
from common import status_label
from lang import tr
from style import page_header

page_header(tr("Méthode", "Method"),
            tr("Ce que fait l'outil, ce qu'il ne fait pas, et pourquoi on peut lui faire confiance.",
               "What the tool does, what it does not do, and why you can trust it."))

st.subheader(tr("Principe : l'IA lit, Python juge", "Principle: the AI reads, Python judges"))
st.write(tr("L'IA recopie seulement ce qui est imprimé. Tous les calculs et toutes les décisions sont faits "
            "par des règles Python simples, testées une par une.",
            "The AI only copies what is printed. Every calculation and every decision is made "
            "by simple Python rules, each one tested."))

RULES = [
    ("C1", "error", tr("HT + TVA = TTC (tolérance 0,02 ou 0,1 %)", "Net + VAT = total (tolerance 0.02 or 0.1%)")),
    ("C2", "warn", tr("Taux de TVA marocain valide à la date de la facture (20 ou 10 % depuis 2026, ou exonéré)",
                      "Moroccan VAT rate valid on the invoice date (20% or 10% since 2026, or exempt)")),
    ("C3", "error", tr("Doublon : même fichier, ou même fournisseur + même numéro (ou même date + même TTC)",
                       "Duplicate: same file, or same supplier + same number (or same date + same total)")),
    ("C4", "warn", tr("Champ manquant : fournisseur, date ou TTC", "Missing field: supplier, date or total")),
    ("C5", "warn", tr("Date dans le futur ou de plus de 2 ans", "Date in the future or more than 2 years old")),
    ("C6", "warn", tr("Lecture douteuse : échec de lecture, ou HT, TVA ou TTC absent du texte",
                      "Doubtful reading: reading failed, or the net, VAT or total is not in the text")),
]
st.dataframe(pd.DataFrame([{tr("Règle", "Rule"): code, tr("Contrôle", "Check"): text, tr("Niveau", "Level"): status_label(level)}
                           for code, level, text in RULES]), width="stretch", hide_index=True)

st.subheader(tr("Limites (version 1)", "Limits (version 1)"))
st.markdown(tr(
    "- Seule la page 1 d'un PDF est lue (l'outil le signale).\n"
    "- Une facture qui mélange plusieurs taux de TVA (20 % et 10 %) est marquée à vérifier, même si elle est juste.\n"
    "- Pas de lignes de détail, pas de rapprochement bancaire, pas de format e-facture DGI.\n"
    "- Ne remplace pas le comptable : il fait gagner du temps de saisie, un humain valide les alertes.\n"
    "- Droit de timbre : une facture payée en espèces avec timbre peut déclencher l'erreur C1, car HT + TVA ≠ TTC.\n"
    "- Confidentialité : en mode IA (Gemini), les images sont envoyées à Google. En mode privé, elles restent sur l'ordinateur. N'envoyez pas de facture confidentielle sans accord écrit du client.",
    "- Only page 1 of a PDF is read (the tool says so).\n"
    "- An invoice that mixes several VAT rates (20% and 10%) is marked to check, even when it is correct.\n"
    "- No line items, no bank reconciliation, no DGI e-invoice format.\n"
    "- It does not replace the accountant: it saves typing time, and a person reviews the alerts.\n"
    "- Stamp duty: an invoice paid in cash with a stamp can trigger error C1, because net + VAT ≠ total.\n"
    "- Privacy: in AI (Gemini) mode, images are sent to Google. In private mode, they stay on the computer. Do not send a confidential invoice without the client's written permission."))
