import re
import sys
from datetime import date
from decimal import Decimal as D
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from invoice_robot.models import Flag, Invoice, Result

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))  # the pages import common, lang, style

VIEWS = ["home", "analyser", "precision", "methode"]
FRENCH = re.compile(r"[éèêàùç]|\b(facture|factures|lecteur|fichier|montant|les|des|une)\b", re.I)


@pytest.fixture(autouse=True)
def no_real_local_ai(monkeypatch):
    """The tests give the same answer whether or not a local AI runs on this computer."""
    monkeypatch.setattr("invoice_robot.reader.local.local_ready", lambda *a: False)
    monkeypatch.delenv("PRIVATE_ONLY", raising=False)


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


@pytest.mark.parametrize("lang, words", [("fr", "Mode privé"), ("en", "Private mode")])
def test_private_mode_comes_first_and_never_mentions_google(lang, words, monkeypatch):
    import common
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setattr("invoice_robot.reader.local.local_ready", lambda *a: True)
    assert common.available_readers()[:2] == ["local", "ai"]
    at = view("analyser", lang)
    assert not at.exception and at.radio[0].value == "local"
    assert any(words in s.value for s in at.success)
    assert not any("Google" in w.value for w in at.warning)


def test_private_reader_is_not_offered_when_the_local_ai_is_off(monkeypatch):
    import common
    monkeypatch.setattr("invoice_robot.reader.local.local_ready", lambda *a: False)
    assert "local" not in common.available_readers()


def test_private_mode_never_creates_the_google_reader(monkeypatch):
    import common
    from invoice_robot.reader.local import LocalReader
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setattr("google.genai.Client", lambda **kw: pytest.fail("Google client created"))
    assert isinstance(common.make_reader("local"), LocalReader)


@pytest.mark.parametrize("lang", ["fr", "en"])
def test_private_mode_shows_an_error_when_the_local_ai_is_gone(lang, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    at = view("analyser", lang, reader="local")
    assert not at.exception and at.radio[0].value == "local"
    assert any("Magnitude" in e.value for e in at.error)
    assert not at.success and not at.button and not at.get("file_uploader")


def test_private_mode_stops_instead_of_switching_to_google(monkeypatch):
    """The local AI closes while the page is open: nothing may go to Google without a new choice."""
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setattr("invoice_robot.reader.local.local_ready", lambda *a: True)
    at = view("analyser", "en")
    assert at.radio[0].value == "local"
    monkeypatch.setattr("invoice_robot.reader.local.local_ready", lambda *a: False)
    at.run()
    assert not at.exception and at.radio[0].value == "local"
    assert any("Magnitude" in e.value for e in at.error)
    assert not at.success and not at.button and not at.get("file_uploader")
    at.radio[0].set_value("ai").run()  # the user can still choose Google, with its warning
    assert any("Google" in w.value for w in at.warning) and at.get("file_uploader")


def test_private_only_never_offers_google(monkeypatch):
    import common
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setenv("PRIVATE_ONLY", "1")
    readers = common.available_readers()
    assert readers[0] == "local" and "ai" not in readers
    at = view("analyser", "en")  # local AI off: an error, never another service
    assert at.radio[0].value == "local" and at.error and not at.get("file_uploader")
    with pytest.raises(ValueError):
        common.make_reader("ai")
