import json
from datetime import date
from decimal import Decimal as D
from pathlib import Path

from invoice_robot.datasets import Sample, cord_labels, sroie_labels
from invoice_robot.evaluate import invoice_from_json, invoice_to_json, score
from invoice_robot.models import Invoice


def inv(**kw):
    base = dict(supplier=None, invoice_number=None, date=None, ht=None, tva=None, ttc=None,
                vat_rate=None, currency=None, country=None)
    base.update(kw)
    return Invoice(**base)


def s(id_, **labels):
    return Sample(id_, Path(f"{id_}.png"), labels)


def test_cord_labels_picks_three_fields():
    gt = json.dumps({"gt_parse": {"sub_total": {"subtotal_price": "60.000", "tax_price": "5.455"},
                                  "total": {"total_price": ["60.000", "70.000"]}}})
    assert cord_labels(gt) == {"subtotal": "60.000", "tax": "5.455", "total": "60.000"}


def test_cord_labels_missing_fields_absent():
    assert cord_labels(json.dumps({"gt_parse": {"total": {"total_price": "9.000"}}})) == {"total": "9.000"}


def test_sroie_labels_from_donut_text():
    text = "<s_total>9.00</s_total><s_date>25/12/2018</s_date><s_company>ABC SDN BHD</s_company><s_address>X</s_address>"
    assert sroie_labels(text) == {"total": "9.00", "date": "25/12/2018", "company": "ABC SDN BHD"}


def test_score_half_right():
    samples = [s("a", total="10.00"), s("b", total="20.00")]
    preds = {"a": inv(ttc=D("10.00")), "b": inv(ttc=D("21.00"))}
    r = score(preds, samples, ["total"])
    assert r["n"] == 2 and r["per_field"]["total"] == 50.0 and r["all_fields"] == 50.0


def test_score_date_normalised():
    r = score({"a": inv(date=date(2025, 3, 14))}, [s("a", date="14/03/2025")], ["date"])
    assert r["per_field"]["date"] == 100.0


def test_score_rupiah_amounts():
    r = score({"a": inv(tva=D("5455"))}, [s("a", tax="5.455")], ["tax"])
    assert r["per_field"]["tax"] == 100.0


def test_score_read_failed_counts_wrong():
    bad = inv(ttc=D("10.00"))
    bad.read_ok = False
    r = score({"a": bad}, [s("a", total="10.00")], ["total"])
    assert r["per_field"]["total"] == 0.0 and r["read_failed"] == 1


def test_score_unlabelled_field_not_scored():
    r = score({"a": inv(ttc=D("1.00")), "b": inv(ttc=D("2.00"))},
              [s("a", total="1.00", tax="0.10"), s("b", total="2.00")], ["total", "tax"])
    assert r["field_n"]["tax"] == 1 and r["per_field"]["tax"] == 0.0


def test_score_missing_prediction_is_not_run():
    r = score({}, [s("a", total="1.00")], ["total"])
    assert r["not_run"] == 1 and r["n"] == 0


def test_company_exact_and_similar():
    r = score({"a": inv(supplier="ABC SDN. BHD.")}, [s("a", company="abc sdn bhd")], ["company"])
    assert r["per_field"]["company"] == 100.0 and r["company_similar_pct"] == 100.0


def test_invoice_json_round_trip():
    i = inv(supplier="X", date=date(2025, 1, 2), ttc=D("3.50"), country="MA")
    assert invoice_from_json(invoice_to_json(i)) == i
