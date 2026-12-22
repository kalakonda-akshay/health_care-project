#!/usr/bin/env python3
"""Build FULL_CODE/shared/rules.json from rules_source.py and verify it.

Checks:
  * every regex compiles
  * every danger-rule `fact` (and aid line / referral step) appears WORD-FOR-WORD in the protocol
    section it cites, so rule text can never invent or alter a protocol statement.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rules_source as S
from chat_source import CHAT  # noqa: E402
from retrieval import STOP  # noqa: E402
import lexicon_source as L  # noqa: E402
import danger_source as D  # noqa: E402
import hinglish_source as H  # noqa: E402
from engine import skel  # noqa: E402

SHARED = HERE.parent / "shared"


def squash(t: str) -> str:
    return re.sub(r"\s+", " ", t.replace("**", "")).strip()


def main():
    sections = {s["id"]: s for s in json.loads((SHARED / "sections.json").read_text(encoding="utf-8"))}
    rules = {
        "version": 1,
        "deva_map": S.DEVA_MAP,
        "subs": S.SUBS,
        "concepts": S.CONCEPTS,
        "contexts": S.CONTEXTS,
        "danger_rules": S.DANGER_RULES,
        "scope_rules": S.SCOPE_RULES,
        "expansions": S.EXPANSIONS,
        "aid_lines": S.AID_LINES,
        "referral_steps": S.REFERRAL_STEPS,
        "refusal_text": S.REFUSAL_TEXT,
        "stopwords": sorted(STOP),
        "chat": CHAT,
    }
    # spelling robustness: exact variants, phonetic targets, words that must never be corrected, negation config
    fuzzy, errors = {}, []
    for t in L.TARGETS:
        canon = L.TARGET_CANON.get(t, t)
        k = skel(t)
        if len(k) < 4:
            errors.append(f"fuzzy target {t}: skeleton '{k}' shorter than 4 letters, use LEX")
        if k in fuzzy and fuzzy[k] != canon:
            errors.append(f"fuzzy collision on '{k}': {fuzzy[k]} / {canon}")
        fuzzy[k] = canon
    known = set(L.KNOWN_EXTRA) | set(S.DEVA_MAP.values()) | set(STOP)
    for sec in sections.values():
        known.update(re.findall(r"[a-z]+", sec["text"].lower()))
    for v in S.DEVA_MAP.values():
        known.update(v.split())
    for pat in list(S.CONCEPTS.values()) + [x[0] for x in S.SUBS + S.EXPANSIONS]:  # every word the rules themselves use is protected
        known.update(re.findall(r"[a-z]{2,}", pat))
    known -= set(L.LEX)  # variants are always rewritten
    short = {}
    for t, canon in L.SHORT_TARGETS.items():
        k = skel(t)
        if len(k) != 3 or (k in short and short[k] != canon):
            errors.append(f"short target {t}: skeleton '{k}' must be exactly 3 letters and unique")
        short[k] = canon
    rules["short"] = short
    import danger_dv as DV
    for i, m in D.MSG.items():  # Devanagari version of every emergency message
        if i in DV.MSG_DV:
            m["dv"] = DV.MSG_DV[i]
    D.STEPS["dv"] = DV.STEPS_DV
    D.ASK_WHO["dv"], D.LIGHT["dv"], D.ALSO["dv"] = DV.ASK_WHO_DV, DV.LIGHT_DV, DV.ALSO_DV
    rules["danger_msgs"] = D.MSG
    rules["danger_steps"] = D.STEPS
    rules["danger_extra"] = {"ask_who": D.ASK_WHO, "light": D.LIGHT, "also": D.ALSO}
    # reviewed Hinglish replies for every non-emergency section: complete, ids real, numbers only from that section
    idre = re.compile(r"\b[A-Z]{2,4}-\d+\.\d+\b")
    for i, sec in sections.items():
        if not i.startswith(("ESC-", "SCP-")) and i not in H.HI:
            errors.append(f"Hinglish reply missing for {i}")
    for i, text in H.HI.items():
        if i not in sections:
            errors.append(f"Hinglish reply for unknown section {i}")
            continue
        for ref in idre.findall(text):
            if ref not in sections:
                errors.append(f"Hinglish {i}: unknown section reference {ref}")
        nums = set(re.findall(r"\d+(?:\.\d+)?", idre.sub(" ", text)))
        words = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10",
                 "once": "1", "twice": "2"}
        low = (sections[i]["text"] + " " + sections[i]["title"]).lower()
        ok = set(re.findall(r"\d+(?:\.\d+)?", low)) | {d for w, d in words.items() if re.search(r"\b" + w + r"\b", low)}
        if nums - ok:
            errors.append(f"Hinglish {i}: numbers {sorted(nums - ok)} are not in the protocol section")
    rules["hi_text"] = H.HI
    esc_leaves = sorted(i for i in sections if i.startswith("ESC-"))
    for i in esc_leaves:
        if i not in D.MSG:
            errors.append(f"danger message missing for {i}")
    for i, m in D.MSG.items():
        if i not in sections:
            errors.append(f"danger message for unknown section {i}")
            continue
        allowed = set(re.findall(r"\d+(?:\.\d+)?", sections[i]["text"] + " " + sections[i]["group"])) | {"108", "102"}
        if i in ("ESC-1.4", "ESC-5.6", "ESC-2.2", "ESC-2.1", "ESC-3.3", "ESC-2.4"):
            allowed |= set(re.findall(r"\d+(?:\.\d+)?", sections["ESC-1.1"]["text"]))
        for lang in ("hi", "en", "dv"):
            if lang not in m:
                errors.append(f"danger message {i}: Devanagari version missing")
                continue
            extra = set(re.findall(r"\d+(?:\.\d+)?", m[lang])) - allowed
            if extra:
                errors.append(f"danger message {i}/{lang}: numbers {sorted(extra)} are not in the protocol section")
    rules["lex"], rules["fuzzy"], rules["known"], rules["neg"] = L.LEX, fuzzy, sorted(known), L.NEG
    for name, pat in S.CONCEPTS.items():
        try:
            re.compile(pat, re.I | re.A)
        except re.error as e:
            errors.append(f"concept {name}: {e}")
    for pat, _ in S.SUBS + S.EXPANSIONS:
        try:
            re.compile(pat, re.I | re.A)
        except re.error as e:
            errors.append(f"pattern {pat}: {e}")
    for r in S.DANGER_RULES:
        sec = sections.get(r["section"])
        if not sec:
            errors.append(f"{r['id']}: unknown section {r['section']}")
            continue
        if squash(r["fact"]) not in squash(sec["text"]):
            errors.append(f"{r['id']}: fact is not word-for-word in {r['section']}:\n   {r['fact']}")
    esc13 = squash(sections["ESC-1.3"]["text"])
    for k, line in S.AID_LINES.items():
        if squash(line) not in esc13 and k != "nomouth":
            errors.append(f"aid {k}: not in ESC-1.3")
        if k == "nomouth" and squash(line) not in esc13:
            errors.append("aid nomouth: not in ESC-1.3")
    esc11 = squash(sections["ESC-1.1"]["text"])
    for step in S.REFERRAL_STEPS:
        if squash(step) not in esc11:
            errors.append(f"referral step not in ESC-1.1: {step[:60]}")
    if squash(S.REFUSAL_TEXT.split(". If")[0]) not in squash(sections["SCP-1.2"]["text"]):
        errors.append("refusal text not in SCP-1.2")
    if errors:
        print("\n".join(errors))
        sys.exit(1)
    (SHARED / "rules.json").write_text(json.dumps(rules, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"rules.json written: {len(S.CONCEPTS)} concepts, {len(S.DANGER_RULES)} danger rules, {len(S.SCOPE_RULES)} scope rules")


if __name__ == "__main__":
    main()
