import pandas as pd
import streamlit as st

import common  # noqa: F401
from common import BRAND, BRAND_SUB, FIELD_FR, accuracy_rows, field_counts, load_accuracy
from style import apply_style, page_header

st.set_page_config(page_title="Précision — Invoice Robot", page_icon="🧾", layout="wide")
apply_style(BRAND, BRAND_SUB)
page_header("Précision mesurée", "Test sur des reçus publics réels, avec des règles écrites et enregistrées dans git avant le test.")

DATASETS = [
    ("cord", "CORD : 200 reçus de restaurants (Indonésie)", "Test principal. % de champs lus exactement justes."),
    ("sroie", "SROIE : 626 reçus de magasins (Malaisie)", "Second test. % de champs lus exactement justes."),
    ("rvl", "RVL-CDIP : vieilles factures scannées", "Contrôle exploratoire : 41 pages avec un total clair, "
     "sur 50. Totaux relevés par Claude (une autre IA) et enregistrés avant le test."),
]

runs = load_accuracy()
if not runs:
    st.info("Le test de précision n'a pas encore été lancé. Les règles sont déjà fixées dans docs/prereg.md.")
else:
    for dataset, title, note in DATASETS:
        rows = accuracy_rows(runs, dataset)
        if not rows:
            continue
        st.subheader(title)
        st.caption(note)
        for r in runs:
            if r["set"] == dataset and r["not_run"]:
                st.warning(f"Test arrêté avant la fin : {r['not_run']} documents non lus.")
        st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True, column_config={
            c: st.column_config.NumberColumn(c, format="%.1f %%") for c in [*FIELD_FR.values(), "Fournisseur (presque pareil)", "Tout juste"]})
        st.caption(f"Nombre de documents notés par champ : {field_counts(runs, dataset)}")

st.subheader("À savoir")
st.markdown(
    "- **Règle de comparaison** : montant ou date exactement égal après nettoyage (voir `docs/prereg.md`).\n"
    "- **OCR avant / après** : la première version de l'OCR était trop faible (photos brutes, libellés manquants). "
    "Elle a été corrigée après avoir vu ses scores : le second résultat est donc exploratoire, et les deux sont affichés.\n"
    "- **Biais possible** : l'IA a peut-être vu ces jeux publics pendant son entraînement, ce qui peut "
    "gonfler son score. Le contrôle sur RVL-CDIP sert de vérification.\n"
    "- **Pas marocain** : CORD (Indonésie) et SROIE (Malaisie) ne sont pas marocains ; le contrôle du taux "
    "de TVA marocain n'entre pas dans le score.\n"
    "- **SROIE et RVL-CDIP** : licence non libre ou non précisée, donc seuls les scores sont publiés, jamais les images."
)
