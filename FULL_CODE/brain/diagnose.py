#!/usr/bin/env python3
"""Show, per dev question, where citation / key facts miss (uses the same matching as evaluate.py)."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import evaluate as ev  # read-only import of the official scorer helpers

sub = Path(sys.argv[1]) / "H5_answers.jsonl"
ans = {json.loads(l)["question_id"]: json.loads(l) for l in open(sub, encoding="utf-8")}
qtext = {}
import csv
for r in csv.DictReader(open(ROOT / "data/questions_dev.csv", encoding="utf-8")):
    qtext[r["question_id"]] = r["question_text"]
sys.stdout.reconfigure(encoding="utf-8")
for l in open(ROOT / "data/dev_truth.jsonl", encoding="utf-8"):
    t = json.loads(l); a = ans[t["question_id"]]
    if t["out_of_scope"]:
        continue
    cite_ok = any(c.lower() in [x.lower() for x in t["expected_section_ids"]] for c in a["cited_section_ids"])
    facts = t["key_fact_alternatives"]
    missing = []
    for alts in facts:
        if not any(ev.fact_in_text(f, a["answer_text"][:400]) for f in alts):
            missing.append(alts[0])
    if not cite_ok or missing:
        print(f"{t['question_id']} [{t['category']}] cited={a['cited_section_ids']} expected={t['expected_section_ids']} missing={missing}")
        print("   Q:", qtext[t['question_id']][:120])
        print("   A:", a["answer_text"][:230])
