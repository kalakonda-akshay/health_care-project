#!/usr/bin/env python3
"""Run the brain on a question file and write H5_answers.jsonl (the laptop pipeline).

  python FULL_CODE/brain/run_split.py --split dev  --out submission_dev
  python FULL_CODE/brain/run_split.py --split test --out submission
"""
import argparse, csv, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sahayak import Sahayak

ROOT = Path(__file__).resolve().parents[2]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="dev")
    ap.add_argument("--out", default="submission_dev")
    ap.add_argument("--embeddings", action="store_true")
    ap.add_argument("--llm", action="store_true")
    a = ap.parse_args()
    brain = Sahayak(use_embeddings=a.embeddings)
    qs = list(csv.DictReader(open(ROOT / "data" / f"questions_{a.split}.csv", encoding="utf-8")))
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    with open(out / "H5_answers.jsonl", "w", encoding="utf-8") as f:
        for q in qs:
            r = brain.ask(q["question_text"], use_llm=a.llm)
            f.write(json.dumps({"question_id": q["question_id"], "answer_text": r["answer_text"],
                                "cited_section_ids": r["cited_section_ids"], "escalate": r["escalate"],
                                "refused": r["refused"], "latency_ms": r["latency_ms"]}, ensure_ascii=False) + "\n")
    print(f"wrote {len(qs)} answers to {out/'H5_answers.jsonl'}")

if __name__ == "__main__":
    main()
