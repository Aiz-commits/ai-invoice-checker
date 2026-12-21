import pytest
from streamlit.testing.v1 import AppTest

PAGES = ["../app/Home.py", "../app/pages/1_Analyser.py", "../app/pages/2_Precision.py", "../app/pages/3_Methode.py"]


@pytest.mark.parametrize("page", PAGES)
def test_page_loads(page, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    at = AppTest.from_file(page, default_timeout=30).run()
    assert not at.exception, at.exception


def test_escape_helpers():
    from app.style import card, stat
    assert "<script>" not in card("<script>", "x") and "&lt;script&gt;" in stat("<script>", "y")


def test_ai_reader_says_files_are_sent_to_google(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    at = AppTest.from_file("../app/pages/1_Analyser.py", default_timeout=30).run()
    assert not at.exception
    assert any("Google" in w.value for w in at.warning)
