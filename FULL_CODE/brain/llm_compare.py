#!/usr/bin/env python3
"""Laptop-only quality check of the reply-writing LLM: runs the SAME prompt + the SAME verifier as the app on normal
(non-danger) questions and reports how many replies pass, how long they take, and the text.

    python FULL_CODE/brain/llm_compare.py <gguf path> [n_questions]
"""
import csv
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from conversation import clean_reply, llm_messages, verify_reply
from sahayak import Sahayak

ROOT = Path(__file__).resolve().parents[2]
EXTRA = ["ORS kaise banate hain aur kitna dena hai", "kab se kab tak calcium dena hai garbhavati ko", "how often should BP and sugar be checked",
         "navjaat ko pehli baar kab nahlana chahiye", "IFA goli kab se shuru karni hai pregnancy mein", "bachche ko dast ho to zinc kitne din dena hai",
         "when is the 9 month vaccine due", "ANC ka pehla checkup kab karwana chahiye"]


def main():
    from llama_cpp import Llama
    path = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 16
    sys.stdout.reconfigure(encoding="utf-8")
    brain = Sahayak()
    llm = Llama(model_path=path, n_ctx=1536, verbose=False)
    qs = [r["question_text"] for r in csv.DictReader(open(ROOT / "data" / "questions_dev.csv", encoding="utf-8"))] + EXTRA
    ok = tot = 0
    times = []
    shown = 0
    for q in qs:
        res = brain.chat(q)
        if res["type"] != "normal":
            continue
        if tot >= n:
            break
        tot += 1
        system, user = llm_messages(brain.chat_cfg, q, [], res["protocol"], res["lang"])
        t0 = time.time()
        out = llm.create_chat_completion(messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                                         max_tokens=150, temperature=0.2, repeat_penalty=1.15)
        dt = time.time() - t0
        text = clean_reply(out["choices"][0]["message"]["content"] or "")
        good = verify_reply(text, res["allowed_text"], q, set(res["key_numbers"]), res["cited_section_ids"], brain.chat_cfg["llm"], res["lang"])
        ok += good
        times.append(dt)
        print(f"[{'PASS' if good else 'fail'}] {dt:4.1f}s  Q: {q[:80]}\n        A: {text[:330]}")
    print(f"\n{Path(path).name}: {ok}/{tot} replies passed the verifier; median {sorted(times)[len(times)//2]:.1f}s per reply on this laptop CPU")


if __name__ == "__main__":
    main()
