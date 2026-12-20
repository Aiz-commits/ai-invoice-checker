import pandas as pd
import streamlit as st

import common  # noqa: F401
from common import BRAND, BRAND_SUB, load_accuracy
from style import apply_style, page_header

st.set_page_config(page_title="Précision — Invoice Robot", page_icon="🧾", layout="wide")
apply_style(BRAND, BRAND_SUB)
page_header("Précision mesurée", "Test sur des reçus publics réels, avec des règles écrites et enregistrées dans git avant le test.")

runs = load_accuracy()
if not runs:
    st.info("Le test de précision n'a pas encore été lancé. Les règles sont déjà fixées dans docs/prereg.md.")
else:
    rows = []
    for r in runs:
        for field, pct in r["per_field"].items():
            rows.append({"Jeu de données": r["set"].upper(), "Lecteur": "IA" if r["reader"] == "ai" else "OCR simple",
                         "Champ": field, "Juste (%)": pct, "n": r["field_n"].get(field)})
        if r.get("stopped_early"):
            st.warning(f"{r['set'].upper()} / {r['reader']} : arrêté avant la fin ({r['not_run']} non lus).")
    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)

st.subheader("À savoir")
st.markdown(
    "- **Règle de comparaison** : montant ou date exactement égal après nettoyage (voir `docs/prereg.md`).\n"
    "- **Biais possible** : l'IA a peut-être vu ces jeux publics pendant son entraînement, ce qui peut "
    "gonfler son score. Un contrôle à la main sur 50 factures RVL-CDIP sert de vérification.\n"
    "- **Pas marocain** : CORD (Indonésie) et SROIE (Malaisie) ne sont pas marocains ; le contrôle du taux "
    "de TVA marocain n'entre pas dans le score.\n"
    "- **SROIE** : licence non précisée, donc seuls les scores sont publiés, jamais les images."
)
