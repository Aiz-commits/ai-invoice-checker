"""English / French: one choice at the top left of every page, and both texts side by side in the code."""
import streamlit as st

LANGUAGES = {"English": "en", "Français": "fr"}


def default_language(locale: str | None) -> str:
    """French for French and Arabic browsers (common in Morocco), English for everyone else."""
    return "Français" if (locale or "").lower()[:2] in ("fr", "ar") else "English"


def choose_language() -> None:
    choice = st.segmented_control("Language / Langue", list(LANGUAGES), default=default_language(st.context.locale),
                                  required=True, key="language", label_visibility="collapsed", bind="query-params")
    st.session_state["lang"] = LANGUAGES.get(choice, "en")


def current() -> str:
    return st.session_state.get("lang", "en")


def tr(fr: str, en: str) -> str:
    return fr if current() == "fr" else en
