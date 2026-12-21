import pandas as pd
import streamlit as st

import common  # noqa: F401
from common import BRAND, BRAND_SUB
from style import apply_style, page_header

st.set_page_config(page_title="Méthode — Invoice Robot", page_icon="🧾", layout="wide")
apply_style(BRAND, BRAND_SUB)
page_header("Méthode", "Ce que fait l'outil, ce qu'il ne fait pas, et pourquoi on peut lui faire confiance.")

st.subheader("Principe : l'IA lit, Python juge")
st.write("L'IA recopie seulement ce qui est imprimé. Tous les calculs et toutes les décisions sont faits "
         "par des règles Python simples, testées une par une.")

st.dataframe(pd.DataFrame([
    {"Règle": "C1", "Contrôle": "HT + TVA = TTC (tolérance 0,02 ou 0,1 %)", "Niveau": "❌ Erreur"},
    {"Règle": "C2", "Contrôle": "Taux de TVA marocain valide à la date de la facture (20 ou 10 % depuis 2026, ou exonéré)", "Niveau": "⚠️ À vérifier"},
    {"Règle": "C3", "Contrôle": "Doublon : même fichier, ou même fournisseur + même numéro (ou même date + même TTC)", "Niveau": "❌ Erreur"},
    {"Règle": "C4", "Contrôle": "Champ manquant : fournisseur, date ou TTC", "Niveau": "⚠️ À vérifier"},
    {"Règle": "C5", "Contrôle": "Date dans le futur ou de plus de 2 ans", "Niveau": "⚠️ À vérifier"},
    {"Règle": "C6", "Contrôle": "Lecture douteuse : échec de lecture, ou HT, TVA ou TTC absent du texte", "Niveau": "⚠️ À vérifier"},
]), width="stretch", hide_index=True)

st.subheader("Limites (version 1)")
st.markdown("- Seule la page 1 d'un PDF est lue (l'outil le signale).\n"
            "- Une facture qui mélange plusieurs taux de TVA (20 % et 10 %) est marquée à vérifier, même si elle est juste.\n"
            "- Pas de lignes de détail, pas de rapprochement bancaire, pas de format e-facture DGI.\n"
            "- Ne remplace pas le comptable : il fait gagner du temps de saisie, un humain valide les alertes.\n"
            "- Droit de timbre : une facture payée en espèces avec timbre peut déclencher l'erreur C1, car HT + TVA ≠ TTC.\n"
            "- Confidentialité : en mode IA, les images sont envoyées à Google. N'envoyez pas de facture confidentielle sans accord écrit du client.")
