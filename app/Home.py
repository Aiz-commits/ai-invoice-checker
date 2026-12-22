"""Entry point: the language choice, the menu, then the chosen page."""
import streamlit as st

import common  # noqa: F401  (adds the project to sys.path)
from common import BRAND
from lang import choose_language, tr
from style import apply_style

st.set_page_config(page_title=BRAND, page_icon="🧾", layout="wide")
choose_language()
page = st.navigation([
    st.Page("views/home.py", title=tr("Accueil", "Home"), default=True),
    st.Page("views/analyser.py", title=tr("Analyser", "Check invoices"), url_path="Analyser"),
    st.Page("views/precision.py", title=tr("Précision", "Accuracy"), url_path="Precision"),
    st.Page("views/methode.py", title=tr("Méthode", "Method"), url_path="Methode"),
])
apply_style(BRAND, tr("Factures → Excel, vérifiées", "Invoices → Excel, checked"))
page.run()
