import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
import common  # noqa: E402
import lang  # noqa: E402
import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def french(monkeypatch):
    monkeypatch.setattr(lang, "current", lambda: "fr")


def _run(set_, reader, **per_field):
    return {"set": set_, "reader": reader, "n": 200, "not_run": 0, "read_failed": 0, "per_field": per_field,
            "field_n": {}, "all_fields": 10.0, "stopped_early": None}


def test_v1_file_is_labelled_and_never_replaces_the_current_run(tmp_path, monkeypatch):
    (tmp_path / "results").mkdir()
    for name, pct in (("accuracy_cord_ocr.json", 27.5), ("accuracy_cord_ocr_v1.json", 9.8)):
        (tmp_path / "results" / name).write_text(json.dumps(_run("cord", "ocr", total=pct)), encoding="utf-8")
    monkeypatch.setattr(common, "ROOT", tmp_path)
    runs = common.load_accuracy()
    assert [(r["version"], r["per_field"]["total"]) for r in runs] == [("", 27.5), ("v1", 9.8)]


def test_accuracy_rows_put_ai_first_then_both_ocr_versions():
    runs = [dict(_run("cord", "ocr", total=9.8), version="v1"), dict(_run("cord", "ocr", total=27.5), version=""),
            dict(_run("cord", "ai", total=99.5), version="")]
    rows = common.accuracy_rows(runs, "cord")
    assert [r["Lecteur"] for r in rows] == ["IA (Gemini)", "OCR simple, après correction", "OCR simple, avant correction"]
    assert [r["Total"] for r in rows] == [99.5, 27.5, 9.8]
    assert common.accuracy_rows(runs, "sroie") == []


def test_unique_names_keeps_both_files_with_the_same_name():
    assert common.unique_names(["a.pdf", "b.pdf", "a.pdf", "a.pdf"]) == ["a.pdf", "b.pdf", "a (2).pdf", "a (3).pdf"]
    assert common.unique_names(["a.pdf", "a (2).pdf", "a.pdf"]) == ["a.pdf", "a (2).pdf", "a (3).pdf"]


def test_accuracy_rows_show_how_many_documents_each_field_was_scored_on():
    run = dict(_run("sroie", "ai", company=85.0, date=94.0), version="", field_n={"company": 626, "date": 620},
               company_similar_pct=90.5)
    [row] = common.accuracy_rows([run], "sroie")
    assert row["Fournisseur (presque pareil)"] == 90.5
    assert common.field_counts([run], "sroie") == "Fournisseur : 626 · Date : 620"


def test_app_reader_retries_a_busy_server(monkeypatch):
    calls = []

    class Busy:
        def read(self, path):
            calls.append(path)
            if len(calls) == 1:
                raise RuntimeError("503 UNAVAILABLE")
            return "read"
    assert common.PatientReader(Busy(), sleep=lambda s: None).read("x") == "read" and len(calls) == 2


def test_unique_names_ignores_case_like_windows():
    assert common.unique_names(["Facture.pdf", "facture.pdf"]) == ["Facture.pdf", "facture (2).pdf"]


def test_all_right_score_comes_right_after_the_reader_name():
    [row] = common.accuracy_rows([dict(_run("cord", "ai", total=99.5), version="")], "cord")
    assert list(row)[:2] == ["Lecteur", "Tout juste"]


def test_github_link_opens_the_project():
    assert dict(common.footer_links())["GitHub"] == "https://github.com/Aiz-commits/ai-invoice-checker"
