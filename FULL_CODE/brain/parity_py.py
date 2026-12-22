#!/usr/bin/env python3
"""Print the Python brain's decisions in the same format as app/tool/parity.dart (BM25 only, no LLM)."""
import csv, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sahayak import Sahayak
sys.stdout.reconfigure(encoding="utf-8")
b = Sahayak(use_embeddings=False)
for r in csv.DictReader(open(sys.argv[1], encoding="utf-8")):
    res = b.ask(r["question_text"])
    print(json.dumps({"id": r["question_id"], "type": res["type"], "cites": res["cited_section_ids"], "text": res["answer_text"], "intent": res["intent"], "reply": res["reply"]}, ensure_ascii=False, separators=(",", ":")))
