"""Load the public datasets (real documents + their human labels)."""
from __future__ import annotations

import io
import json
import re
from dataclasses import dataclass
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"

CORD_REPO = "naver-clova-ix/cord-v2"
CORD_FILES = {
    "test": "data/test-00000-of-00001-9c204eb3f4e11791.parquet",
    "validation": "data/validation-00000-of-00001-cc3c5779fe22e8ca.parquet",
}
SROIE_REPO = "rajistics/sroie"
SROIE_FILES = [
    "data/train-00000-of-00002-6faf7ea2b2edf041.parquet",
    "data/train-00001-of-00002-0456f9e2e5b319c7.parquet",
]

RVL_REPO = "jordyvl/rvl_cdip_100_examples_per_class"
RVL_FILES = [
    "data/test-00000-of-00001-d5e0db6590d27073.parquet",
    "data/validation-00000-of-00001-00031909a6e73300.parquet",
]
RVL_INVOICE = 11
RVL_LABELS = RAW.parent.parent / "results" / "rvl_hand_labels.json"


@dataclass
class Sample:
    id: str
    image_path: Path
    labels: dict[str, str]


def _first(value):
    if isinstance(value, list):
        return value[0] if value else None
    return value


def cord_labels(ground_truth: str) -> dict[str, str]:
    """CORD gt_parse -> {'subtotal', 'tax', 'total'} (only the ones present)."""
    gt = json.loads(ground_truth).get("gt_parse", {})
    sub = _first(gt.get("sub_total")) or {}
    tot = _first(gt.get("total")) or {}
    pairs = {"subtotal": _first(sub.get("subtotal_price")) if isinstance(sub, dict) else None,
             "tax": _first(sub.get("tax_price")) if isinstance(sub, dict) else None,
             "total": _first(tot.get("total_price")) if isinstance(tot, dict) else None}
    return {k: str(v) for k, v in pairs.items() if v not in (None, "")}


def sroie_labels(text: str) -> dict[str, str]:
    """Donut-style '<s_total>9.00</s_total>...' -> {'company', 'date', 'total'}."""
    found = dict(re.findall(r"<s_(\w+)>(.*?)</s_\1>", text or "", flags=re.S))
    return {k: found[k].strip() for k in ("total", "date", "company") if found.get(k, "").strip()}


def _download(repo: str, filename: str, set_name: str) -> Path:
    from huggingface_hub import hf_hub_download

    return Path(hf_hub_download(repo, filename, repo_type="dataset", local_dir=str(RAW / set_name)))


def _save_image(image_bytes: bytes, path: Path) -> Path:
    if not path.exists():
        from PIL import Image

        path.parent.mkdir(parents=True, exist_ok=True)
        Image.open(io.BytesIO(image_bytes)).convert("RGB").save(path)
    return path


def load_cord(splits: tuple[str, ...] = ("test", "validation"), limit: int | None = None) -> list[Sample]:
    import pyarrow.parquet as pq

    samples: list[Sample] = []
    for split in splits:
        table = pq.read_table(_download(CORD_REPO, CORD_FILES[split], "cord"))
        for i, row in enumerate(table.to_pylist()):
            sid = f"cord-{split}-{i:03d}"
            img = _save_image(row["image"]["bytes"], RAW / "cord" / "images" / f"{sid}.png")
            samples.append(Sample(sid, img, cord_labels(row["ground_truth"])))
    return samples[:limit] if limit else samples


def load_sroie(limit: int | None = None) -> list[Sample]:
    """All 626 images of the mirror (it only has a 'train' split; nothing is trained on it)."""
    import pyarrow.parquet as pq

    samples: list[Sample] = []
    for filename in SROIE_FILES:
        table = pq.read_table(_download(SROIE_REPO, filename, "sroie"))
        text_col = next(c for c in table.column_names if c != "image")
        for row in table.to_pylist():
            sid = f"sroie-{len(samples):03d}"
            img = _save_image(row["image"]["bytes"], RAW / "sroie" / "images" / f"{sid}.png")
            samples.append(Sample(sid, img, sroie_labels(str(row[text_col]))))
    return samples[:limit] if limit else samples


def load_rvl_invoices(n: int = 50) -> list[Sample]:
    """The first n 'invoice' pages (label 11) of a small RVL-CDIP copy. No labels: checked by hand.

    The original repo is one 38 GB archive, so we use a public 88 MB sample of its test + validation splits."""
    import pyarrow.parquet as pq

    samples: list[Sample] = []
    for filename in RVL_FILES:
        for row in pq.read_table(_download(RVL_REPO, filename, "rvl")).to_pylist():
            if row["label"] != RVL_INVOICE:
                continue
            sid = f"rvl-{len(samples):03d}"
            img = _save_image(row["image"]["bytes"], RAW / "rvl" / "images" / f"{sid}.png")
            samples.append(Sample(sid, img, {}))
    return samples[:n]


def load_rvl_labelled(limit: int | None = None, labels_file: Path = RVL_LABELS) -> list[Sample]:
    """RVL invoices with the hand-read totals. Pages without a clear printed total keep empty labels."""
    totals = json.loads(labels_file.read_text(encoding="utf-8"))["total"]
    samples = load_rvl_invoices()
    for s in samples:
        if s.id in totals:
            s.labels = {"total": totals[s.id]}
    return samples[:limit] if limit else samples
