"""Run a reader over a public dataset and score it with the pre-registered rules.

Usage:  .venv\\Scripts\\python scripts/run_eval.py --set cord --reader ai [--limit 20] [--delay 6]

Every prediction is appended to results/raw/<set>_<reader>.jsonl right away, so a run stopped by the
free quota can be resumed later: documents already done are skipped.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from invoice_robot import config  # noqa: E402
from invoice_robot.datasets import load_cord, load_rvl_labelled, load_sroie  # noqa: E402
from invoice_robot.reader.ai import with_retry  # noqa: E402
from invoice_robot.evaluate import invoice_from_json, invoice_to_json, score  # noqa: E402

FIELDS = {"cord": ["subtotal", "tax", "total"], "sroie": ["company", "date", "total"], "rvl": ["total"]}


def make_reader(name: str):
    if name == "ocr":
        from invoice_robot.reader.ocr import OCRReader
        return OCRReader()
    import os

    from google import genai

    from invoice_robot.reader.ai import AIReader
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        sys.exit("GEMINI_API_KEY is missing in .env")
    return AIReader(genai.Client(api_key=key), config.GEMINI_MODEL)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=["cord", "sroie", "rvl"], required=True)
    ap.add_argument("--reader", choices=["ai", "ocr"], required=True)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--delay", type=float, default=6.0, help="seconds between AI calls (free-tier rate limit)")
    args = ap.parse_args()

    loader = {"cord": load_cord, "sroie": load_sroie, "rvl": load_rvl_labelled}[args.set]
    samples = loader(limit=args.limit)
    raw = ROOT / "results" / "raw" / f"{args.set}_{args.reader}.jsonl"
    raw.parent.mkdir(parents=True, exist_ok=True)
    preds = {}
    if raw.exists():
        for line in raw.read_text(encoding="utf-8").splitlines():
            rec = json.loads(line)
            preds[rec["id"]] = invoice_from_json(rec["invoice"])

    reader = make_reader(args.reader)
    stopped = None
    with raw.open("a", encoding="utf-8") as out:
        for i, sample in enumerate(samples, 1):
            if sample.id in preds:
                continue
            try:
                inv = with_retry(lambda: reader.read(sample.image_path)) if args.reader == "ai" else reader.read(sample.image_path)
            except Exception as exc:  # quota / network: stop, keep what we have
                stopped = f"{type(exc).__name__}: {exc}"[:300]
                print(f"Stopped at {sample.id}: {type(exc).__name__}: {exc}")
                break
            preds[sample.id] = inv
            out.write(json.dumps({"id": sample.id, "invoice": invoice_to_json(inv)}, ensure_ascii=False) + "\n")
            out.flush()
            print(f"[{i}/{len(samples)}] {sample.id} ttc={inv.ttc} ok={inv.read_ok}")
            if args.reader == "ai":
                time.sleep(args.delay)

    result = score(preds, samples, FIELDS[args.set])
    result.update({"set": args.set, "reader": args.reader, "model": config.GEMINI_MODEL if args.reader == "ai" else "tesseract",
                   "stopped_early": stopped, "limit": args.limit})
    path = ROOT / "results" / f"accuracy_{args.set}_{args.reader}.json"
    path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
