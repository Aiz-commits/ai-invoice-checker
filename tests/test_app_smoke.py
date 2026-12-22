import re
from datetime import date
from decimal import Decimal as D

import pytest
from streamlit.testing.v1 import AppTest

from invoice_robot.models import Flag, Invoice, Result

VIEWS = ["home", "analyser", "precision", "methode"]
FRENCH = re.compile(r"[éèêàùç]|\b(facture|factures|lecteur|fichier|montant|les|des|une)\b", re.I)


def view(name, lang, **state):
    """Run one page alone, in one language."""
    at = AppTest.from_file(f"../app/views/{name}.py", default_timeout=30)
    at.session_state["lang"] = lang
    for key, value in state.items():
        at.session_state[key] = value
    return at.run()


def shown(at):
    texts = [getattr(e, "value", "") for kind in ("markdown", "subheader", "caption", "info", "warning", "error", "success")
             for e in getattr(at, kind)]
    for table in at.dataframe:
        texts += [str(c) for c in table.value.columns] + [str(v) for v in table.value.to_numpy().ravel()]
    texts += [w.label for kind in ("radio", "button", "selectbox") for w in getattr(at, kind)]
    return [t for t in map(str, texts) if t.strip() and "<style>" not in t]


def a_result():
    inv = Invoice("Atlas", "F-1", date(2026, 12, 1), D("1000"), D("200"), D("1250"), D("20"), "MAD", "MA")
    return [Result("a.pdf", inv, [Flag("C1", "error", "HT + TVA ≠ TTC", "Net + VAT ≠ total")], "error")]


@pytest.mark.parametrize("lang", ["fr", "en"])
@pytest.mark.parametrize("name", VIEWS)
def test_page_loads_in_both_languages(name, lang, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    at = view(name, lang, results=a_result())
    assert not at.exception, at.exception
    text = " ".join(shown(at))
    assert text
    assert bool(FRENCH.search(text)) == (lang == "fr"), FRENCH.findall(text)


def test_the_choice_changes_the_page():
    at = AppTest.from_file("../app/Home.py", default_timeout=30).run()
    assert not at.exception and "How it works" in [s.value for s in at.subheader]
    at.segmented_control(key="language").set_value("Français").run()
    assert not at.exception and "Comment ça marche" in [s.value for s in at.subheader]


@pytest.mark.parametrize("locale, expected", [("fr-FR", "Français"), ("ar-MA", "Français"), ("en-US", "English"),
                                              ("de-DE", "English"), (None, "English")])
def test_first_language_follows_the_browser(locale, expected):
    from app.lang import default_language
    assert default_language(locale) == expected


def test_escape_helpers():
    from app.style import card, stat
    assert "<script>" not in card("<script>", "x") and "&lt;script&gt;" in stat("<script>", "y")


@pytest.mark.parametrize("lang", ["fr", "en"])
def test_ai_reader_says_files_are_sent_to_google(lang, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    at = view("analyser", lang)
    assert not at.exception
    assert any("Google" in w.value for w in at.warning)


def test_the_reader_stays_chosen_when_the_language_changes(monkeypatch):
    import common
    monkeypatch.setattr(common, "available_readers", lambda: ["ai", "ocr"])
    at = view("analyser", "en")
    at.radio[0].set_value("ocr").run()
    at.session_state["lang"] = "fr"
    at.run()
    assert not at.exception and at.radio[0].label == "Lecteur" and at.radio[0].value == "ocr"
