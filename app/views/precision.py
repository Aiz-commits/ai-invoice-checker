import pandas as pd
import streamlit as st

import common  # noqa: F401
from common import accuracy_rows, field_counts, load_accuracy
from lang import tr
from style import page_header

page_header(tr("Précision mesurée", "Measured accuracy"),
            tr("Test sur des reçus publics réels, avec des règles écrites et enregistrées dans git avant le test.",
               "Tested on real public receipts, with the rules written and saved in git before the test."))

DATASETS = [
    ("cord", tr("CORD : 200 reçus de restaurants (Indonésie)", "CORD: 200 restaurant receipts (Indonesia)"),
     tr("Test principal. % de champs lus exactement justes.", "Main test. % of fields read exactly right.")),
    ("sroie", tr("SROIE : 626 reçus de magasins (Malaisie)", "SROIE: 626 shop receipts (Malaysia)"),
     tr("Second test. % de champs lus exactement justes.", "Second test. % of fields read exactly right.")),
    ("rvl", tr("RVL-CDIP : vieilles factures scannées", "RVL-CDIP: old scanned invoices"),
     tr("Contrôle exploratoire : 41 pages avec un total clair, sur 50. "
        "Totaux relevés par Claude (une autre IA) et enregistrés avant le test.",
        "Exploratory check: 41 pages with a clear total, out of 50. "
        "Totals noted by Claude (another AI) and saved before the test.")),
]

runs = load_accuracy()
if not runs:
    st.info(tr("Le test de précision n'a pas encore été lancé. Les règles sont déjà fixées dans docs/prereg.md.",
               "The accuracy test has not run yet. The rules are already set in docs/prereg.md."))
else:
    for dataset, title, note in DATASETS:
        rows = accuracy_rows(runs, dataset)
        if not rows:
            continue
        st.subheader(title)
        st.caption(note)
        for r in runs:
            if r["set"] == dataset and r["not_run"]:
                st.warning(tr(f"Test arrêté avant la fin : {r['not_run']} documents non lus.",
                              f"Test stopped early: {r['not_run']} documents not read."))
        st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True, column_config={
            c: st.column_config.NumberColumn(c, format=tr("%.1f %%", "%.1f%%"))
            for c, value in rows[0].items() if isinstance(value, float)})
        st.caption(tr("Nombre de documents notés par champ : ", "Documents scored per field: ") + field_counts(runs, dataset))

st.subheader(tr("À savoir", "Good to know"))
st.markdown(tr(
    "- **Règle de comparaison** : montant ou date exactement égal après nettoyage (voir `docs/prereg.md`).\n"
    "- **OCR avant / après** : la première version de l'OCR était trop faible (photos brutes, libellés manquants). "
    "Elle a été corrigée après avoir vu ses scores : le second résultat est donc exploratoire, et les deux sont affichés.\n"
    "- **Biais possible** : l'IA a peut-être vu ces jeux publics pendant son entraînement, ce qui peut "
    "gonfler son score. Le contrôle sur RVL-CDIP sert de vérification.\n"
    "- **Pas marocain** : CORD (Indonésie) et SROIE (Malaisie) ne sont pas marocains ; le contrôle du taux "
    "de TVA marocain n'entre pas dans le score.\n"
    "- **SROIE et RVL-CDIP** : licence non libre ou non précisée, donc seuls les scores sont publiés, jamais les images.",
    "- **How it is compared**: the amount or date must be exactly equal after clean-up (see `docs/prereg.md`).\n"
    "- **OCR before / after**: the first version of the OCR was too weak (raw photos, missing labels). "
    "It was fixed after seeing its scores, so the second result is exploratory and both are shown.\n"
    "- **Possible bias**: the AI may have seen these public sets during its training, which can "
    "raise its score. The RVL-CDIP check is there to test this.\n"
    "- **Not Moroccan**: CORD (Indonesia) and SROIE (Malaysia) are not Moroccan; the Moroccan VAT rate "
    "check is not part of the score.\n"
    "- **SROIE and RVL-CDIP**: the license is not open or not stated, so only the scores are published, never the images."
))
