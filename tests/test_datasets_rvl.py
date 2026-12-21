import io

import pyarrow as pa
import pyarrow.parquet as pq
from PIL import Image

from invoice_robot import datasets


def _png(shade):
    buf = io.BytesIO()
    Image.new("L", (20, 30), shade).save(buf, format="PNG")
    return {"bytes": buf.getvalue(), "path": None}


def test_rvl_keeps_only_invoices_in_file_order(tmp_path, monkeypatch):
    files = []
    for name, labels in (("a", [11, 3]), ("b", [0, 11, 11])):
        path = tmp_path / f"{name}.parquet"
        pq.write_table(pa.table({"image": [_png(i * 40) for i in range(len(labels))], "label": labels}), path)
        files.append(path)
    monkeypatch.setattr(datasets, "RAW", tmp_path / "raw")
    monkeypatch.setattr(datasets, "RVL_FILES", ["a.parquet", "b.parquet"])
    monkeypatch.setattr(datasets, "_download", lambda repo, filename, set_name: tmp_path / filename)

    samples = datasets.load_rvl_invoices()
    assert [s.id for s in samples] == ["rvl-000", "rvl-001", "rvl-002"]
    assert all(s.image_path.exists() and s.labels == {} for s in samples)
    assert len(datasets.load_rvl_invoices(n=2)) == 2


def test_rvl_labelled_only_sets_hand_read_totals(tmp_path, monkeypatch):
    labels = tmp_path / "labels.json"
    labels.write_text('{"total": {"rvl-001": "12.50"}}', encoding="utf-8")
    monkeypatch.setattr(datasets, "load_rvl_invoices",
                        lambda: [datasets.Sample(f"rvl-00{i}", tmp_path, {}) for i in range(3)])
    assert [s.labels for s in datasets.load_rvl_labelled(labels_file=labels)] == [{}, {"total": "12.50"}, {}]
