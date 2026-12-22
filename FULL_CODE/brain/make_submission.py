#!/usr/bin/env python3
"""Builds the three Phase-2 files into submission/ (run from the project root, next to data/):

  python FULL_CODE/brain/make_submission.py

  submission/H5_answers.jsonl    one line per test question (the laptop pipeline, keyword search + Hinglish word map)
  submission/H5_visit_list.csv   member_id,due_item,priority   (rule engine, no AI, whole register)
  submission/H5_footprint.json   disk / memory / speed of the shipped (rules + keyword search) assistant
"""
import csv, json, statistics, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SUB = ROOT / "submission"


def main() -> None:
    SUB.mkdir(exist_ok=True)
    import psutil
    # 1. answers (same code the phone app mirrors); keyword search only, no model
    subprocess.run([sys.executable, str(HERE / "run_split.py"), "--split", "test", "--out", str(SUB)], check=True)
    # 2. visit list for the whole register, exactly the three required columns
    tmp = SUB / "_visit_full.csv"
    subprocess.run([sys.executable, str(HERE / "visit_list.py"), "--out", str(tmp)], check=True)
    rows = list(csv.DictReader(open(tmp, encoding="utf-8")))
    with open(SUB / "H5_visit_list.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["member_id", "due_item", "priority"])
        for r in rows:
            w.writerow([r["member_id"], r["due_item"], r["priority"]])
    tmp.unlink()
    # 3. footprint: peak memory of one full pass over the test questions in a fresh process, median latency from the answers
    peak = subprocess.run([sys.executable, "-c",
        "import sys,csv,psutil;sys.path.insert(0,r'%s');from sahayak import Sahayak;b=Sahayak();"
        "qs=list(csv.DictReader(open(r'%s',encoding='utf-8')));[b.ask(q['question_text']) for q in qs];"
        "print(psutil.Process().memory_info().rss/1048576)" % (HERE, ROOT / "data" / "questions_test.csv")],
        capture_output=True, text=True, check=True).stdout.strip()
    lat = [json.loads(l)["latency_ms"] for l in open(SUB / "H5_answers.jsonl", encoding="utf-8")]
    size = sum((ROOT / "FULL_CODE" / "shared" / n).stat().st_size for n in ("rules.json", "sections.json")) / 1048576
    fp = {
        "model_names": ["none (hard-coded danger rules + BM25 keyword search + Hinglish word map)"],
        "model_size_mb": round(size, 2),
        "peak_ram_mb": round(float(peak)),
        "median_latency_ms_cpu": round(statistics.median(lat), 2),
        "offline": True,
        "notes": "Rules and protocol text only (rules.json + sections.json). Measured on a laptop CPU in a fresh Python process, "
                 "peak RSS over all 200 test questions. An optional Qwen2.5-0.5B rewrite and laptop embeddings exist but are OFF in this submission.",
    }
    (SUB / "H5_footprint.json").write_text(json.dumps(fp, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(fp, indent=2))


if __name__ == "__main__":
    main()
