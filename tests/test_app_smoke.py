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
