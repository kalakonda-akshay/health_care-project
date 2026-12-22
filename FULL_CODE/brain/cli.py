#!/usr/bin/env python3
"""Sahayak command line (laptop, fully offline).

  python FULL_CODE/brain/cli.py ask "garbhvati ko tez bukhar aur jhatke aa rahe hain"
  python FULL_CODE/brain/cli.py ask --llm --emb "3rd ANC kab hota hai?"
  python FULL_CODE/brain/cli.py repl [--llm] [--emb]
  python FULL_CODE/brain/cli.py visits --asha ASHA-KQXR [--village Sitapahari] [--today 2026-10-26]
  python FULL_CODE/brain/cli.py footprint [--llm] [--emb]

--llm : rewrite the card in simple Hinglish with Qwen2.5-0.5B (llama-cpp-python, CPU). Needs `python download_models.py`.
--emb : add multilingual-e5-small embeddings to retrieval (laptop only; the phone uses BM25 + word map).
Danger-sign and out-of-scope decisions are ALWAYS made by rules first; the LLM never decides them.
"""
from __future__ import annotations

import argparse
import json
import statistics
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(encoding="utf-8")

from sahayak import Sahayak  # noqa: E402


def build(args) -> Sahayak:
    llm = None
    if getattr(args, "llm", False):
        try:
            from llm import LocalLLM
            llm = LocalLLM(__import__("engine").load_rules()["chat"])
        except Exception as e:  # lite mode: never block on the model
            print(f"[lite mode] LLM not available ({e}); showing protocol cards only.", file=sys.stderr)
    return Sahayak(use_embeddings=getattr(args, "emb", False), llm=llm)


def show(r: dict) -> None:
    if r["type"] == "danger":
        print("\n!!! REFER IMMEDIATELY (turant refer karein) !!!   [found by danger-sign rules, not AI]")
        print(r["answer_text"])
        print("Steps:")
        for i, s in enumerate(r["danger"]["steps"], 1):
            print(f"  {i}. {s}")
        for a in r["danger"]["first_aid"]:
            print(f"  - {a}")
    elif r["type"] == "refused":
        print("\n[Outside protocol book]")
        print(r["answer_text"])
    else:
        print("\n[No danger sign found]")
        if r.get("llm_text"):
            print("Simple Hinglish (on-device AI):", r["llm_text"], "\n")
        print(r["answer_text"])
    print(f"cited: {', '.join(r['cited_section_ids'])}   ({r['latency_ms']} ms)")


def cmd_ask(a) -> None:
    b = build(a)
    show(b.ask(" ".join(a.question), use_llm=a.llm))


def cmd_repl(a) -> None:
    b = build(a)
    print("Sahayak (offline). Type a question, or 'q' to quit.")
    while True:
        try:
            q = input("\n> ").strip()
        except EOFError:
            break
        if q.lower() in {"q", "quit", "exit"}:
            break
        if q:
            show(b.ask(q, use_llm=a.llm))


def cmd_visits(a) -> None:
    out = ROOT / "FULL_CODE" / "app" / "assets" / "_cli_visits.json"
    subprocess.run([sys.executable, str(HERE / "visit_list.py"), "--register", str(ROOT / "data" / "household_register.csv"),
                    "--out", str(out.with_suffix(".csv")), "--today", a.today, "--app-json", str(out)],
                   check=True, stdout=subprocess.DEVNULL)
    d = json.loads(out.read_text(encoding="utf-8"))
    out.unlink(missing_ok=True)
    out.with_suffix(".csv").unlink(missing_ok=True)
    items = [i for i in d["items"] if (not a.asha or i["asha_id"] == a.asha) and (not a.village or i["village"] == a.village)]
    items.sort(key=lambda i: (i["priority"], i["due_date"]))
    print(f"Visit list for {d['today']}: {len(items)} items")
    for p in (1, 2, 3):
        sub = [i for i in items if i["priority"] == p]
        print(f"\nPriority {p} ({len(sub)})")
        for i in sub:
            print(f"  {i['name']:<22} {i['item']:<14} {i['status']:<14} {i['village']:<16} {i['reason']}")


def cmd_footprint(a) -> None:
    import psutil
    b = build(a)
    qs = ["3rd ANC kab hota hai?", "garbhvati ko tez bukhar aur jhatke aa rahe hain", "kya main BP ki dawa de sakti hoon?",
          "bachche ko MR ka pehla teeka kab lagta hai", "mahila ko hb 8 hai kya karein"] * 3
    ts = []
    for q in qs:
        t = time.perf_counter()
        b.ask(q, use_llm=a.llm)
        ts.append((time.perf_counter() - t) * 1000)
    rss = psutil.Process().memory_info().rss / 1048576
    print(f"answers: {len(ts)}  median {statistics.median(ts):.0f} ms  p95 {sorted(ts)[int(len(ts) * .95) - 1]:.0f} ms  process RSS {rss:.0f} MB")
    if a.llm:
        from llm import GGUF
        print(f"LLM file: {GGUF.name}  {GGUF.stat().st_size / 1048576:.0f} MB")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, fn in (("ask", cmd_ask), ("repl", cmd_repl), ("footprint", cmd_footprint)):
        s = sub.add_parser(name)
        s.add_argument("--llm", action="store_true")
        s.add_argument("--emb", action="store_true")
        if name == "ask":
            s.add_argument("question", nargs="+")
        s.set_defaults(fn=fn)
    s = sub.add_parser("visits")
    s.add_argument("--asha")
    s.add_argument("--village")
    s.add_argument("--today", default="2026-10-26")
    s.set_defaults(fn=cmd_visits)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
