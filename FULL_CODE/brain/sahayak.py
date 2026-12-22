"""Sahayak brain: one question in -> one answer out.

Pipeline (same in the Android app):
  normalise -> DANGER RULES (no AI) -> SCOPE RULES (no AI) -> RETRIEVAL -> ANSWER CARD
The optional small LLM only rephrases an already-built, already-cited answer. It never decides
danger or scope and never supplies numbers.
"""
from __future__ import annotations

import re
import time

from engine import check_danger, check_scope, load_rules, normalise, rx, scrub_negated, search_text, strip_injection
from conversation import (classify_intent, clean_reply, lang_of, numbers, is_followup, rewrite_followup, smalltalk, verify_reply, llm_messages, _ID)
from interpret import interpret
from retrieval import Retriever, tokenize

BUDGET = 400  # evaluate.py only reads the first 400 characters of answer_text


def join_units(lines: list[str]) -> str:
    """Join clean units into one passage: sentences with a space, table rows with '; '."""
    out = ""
    for l in lines:
        l = l.strip()
        if l:
            out = l if not out else out + (" " if out[-1] in ".!?)" else "; ") + l
    return re.sub(r"\s+", " ", out).strip()


def sq(t: str) -> str:
    return re.sub(r"\s+", " ", t).strip()


def pretty_lines(section: dict) -> list[str]:
    """Section lines with markdown tables turned into 'a – b' rows."""
    out = []
    for l in section["lines"]:
        if l.startswith("|"):
            cells = [c.strip() for c in l.strip("|").split("|")]
            out.append(" – ".join(cells))
        else:
            out.append(l)
    return out


class Sahayak:
    def __init__(self, use_embeddings: bool = False, llm=None):
        self.rules = load_rules()
        self.retriever = Retriever(rules=self.rules, use_embeddings=use_embeddings)
        self.sections = self.retriever.by_id
        self.llm = llm
        # lowest top-score an answer may have before we say "not in my protocol book"
        self.min_bm25 = 1.0
        self.chat_cfg = self.rules["chat"]

    # ------------------------------------------------------------------ danger
    def danger_answer(self, fired: list[dict]) -> dict:
        first = fired[0]
        cites = [first["section"]]
        facts = [first["fact"]]
        for r in fired[1:]:
            if r["section"] not in cites and len(cites) < 2:
                cites.append(r["section"])
                facts.append(r["fact"])
        head = "REFER IMMEDIATELY (turant refer karein). "
        text = head + facts[0] + f" ({cites[0]})"
        if len(facts) > 1 and len(text) + len(facts[1]) + len(cites[1]) + 6 <= BUDGET + 120:
            text += " Also: " + facts[1] + f" ({cites[1]})"
        aid = [self.rules["aid_lines"][r["aid"]] for r in fired if r.get("aid")]
        aid = list(dict.fromkeys(aid))
        text += " Call 108 or 102 now."
        return {
            "type": "danger", "escalate": True, "refused": False,
            "answer_text": text, "cited_section_ids": cites,
            "danger": {"rules": [r["id"] for r in fired], "facts": facts, "sections": cites,
                       "steps": self.rules["referral_steps"], "first_aid": aid},
        }

    def danger_reply(self, res: dict, norm: str, lang: str) -> str:
        """The fixed, reviewed message for the red card (never written by the AI)."""
        msgs, extra = self.rules["danger_msgs"], self.rules["danger_extra"]
        secs = res["danger"]["sections"]
        text = msgs[secs[0]][lang]
        if len(secs) > 1 and secs[1] in msgs and secs[1] not in ("ESC-1.1", "ESC-1.2", "ESC-1.3", "ESC-1.4") and secs[0] != secs[1]:
            text += f" {extra['also'][lang]} {msgs[secs[1]][lang]}"
        clean, light = scrub_negated(norm, self.rules)
        c = self.rules["concepts"]
        if set(secs) <= {"ESC-1.2", "ESC-1.4"} and (rx(c["convulsion"]).search(clean) or rx(c["unconscious"]).search(clean)):
            text += " " + extra["ask_who"][lang]
        if light:
            text += " " + extra["light"][lang]
        dn = self.chat_cfg["danger_notes"]
        if rx(dn["hearsay"]).search(norm):
            text += " " + dn["hearsay_" + lang]
        if rx(dn["male"]).search(norm) and rx(c["strong_preg"]).search(clean) and not rx(dn["female"]).search(norm):
            text += " " + dn["male_" + lang]
        if rx(dn["past"]).search(norm):
            text += " " + dn["past_" + lang]
        res["danger"]["steps"] = self.rules["danger_steps"][lang]
        return text

    def signals(self, rule: dict, norm: str) -> list[str]:
        """The words of her message that made this rule fire, in plain form (shown as "Why this was flagged")."""
        clean, _ = scrub_negated(norm, self.rules)
        c = self.rules["concepts"]
        names: list[str] = []

        ctxs, seen = self.rules["contexts"], set()

        def walk(e):
            if isinstance(e, dict):
                if "c" in e:
                    names.append(e["c"])
                if "x" in e and e["x"] not in seen and e["x"] in ctxs:   # a context (e.g. "pregnant woman"): look inside it too
                    seen.add(e["x"])
                    walk(ctxs[e["x"]])
                for v in e.values():
                    walk(v)
            elif isinstance(e, list):
                for v in e:
                    walk(v)
        walk(rule["when"])
        out: list[str] = []
        for n in dict.fromkeys(names):
            for m in rx(c[n]).finditer(clean):
                w = m.group(0).strip()
                if w and w != "xneg" and w not in out:
                    out.append(w)
        if True:   # readings she gave (e.g. 65 breaths per minute, BP 150/100) are part of why it was flagged
            out += [x for x in re.findall(r"\d+(?:\.\d+)?(?:/\d+)?(?:\s*(?:per\s*min\w*|mmhg|mg/?dl|g/?dl|degree|kg|cm))?", clean) if x not in out]
        return out[:6]

    def net_escalate(self, raw: str, norm: str) -> list[dict]:
        """Safety net #1: no rule fired, but retrieval's best section is a danger-sign (ESC) section, strongly, and the
        wording says it is happening now (not a "what are the signs" question) -> escalate with that section's rule."""
        cfg = self.chat_cfg["net"]
        if scrub_negated(norm, self.rules)[0] != norm:
            return []
        hits, _ = self.retriever.search(raw, norm, k=1)
        sid, _, b1 = hits[0]
        if not sid.startswith("ESC-") or sid in ("ESC-1.1", "ESC-1.2", "ESC-1.3") or b1 < cfg["min_bm25"]:
            return []
        if rx(cfg["info"]).search(norm) or not rx(cfg["present"]).search(norm):
            return []
        for r in self.rules["danger_rules"]:
            if r["section"] == sid:
                return [r]
        return []

    # ------------------------------------------------------------------ refusal
    def refusal_reply(self, rule: dict | None, lang: str) -> str:
        """Specific refusal: WHAT is outside the protocol book and WHERE to go (falls back to the general text)."""
        by = self.chat_cfg["refusal_by"].get((rule or {}).get("id", ""))
        return (by or self.chat_cfg["refusal"])[lang]

    def guard(self, norm: str) -> str:
        """"empty" (nothing readable) or "gibberish" (no word the book or the word map knows) or ""."""
        if not re.search(r"[a-z0-9\u0900-\u097f]", norm):
            return "empty"
        toks = tokenize(norm)
        if re.search(r"\d", norm) or not toks or len(toks) > self.chat_cfg["guard"]["max_unknown_tokens"]:
            return ""
        known = set(self.rules.get("known", [])) | set(self.rules["lex"].values())
        if any(t in self.retriever.idf or t in known for t in toks) or any(w in known for w in norm.split()):
            return ""
        return "gibberish"

    def frame_prefix(self, norm: str, history: list[dict]) -> str:
        """WHO she is talking about, carried from the last turns, when this message names nobody ("ab khoon bhi aa raha hai")."""
        cfg, conc = self.chat_cfg["frame"], self.rules["concepts"]
        if any(rx(conc[n]).search(norm) for n in cfg["concepts"]):
            return ""
        for h in reversed(history[-cfg["turns"]:]):
            q = h.get("normalised") or ""
            found = [m.group(0) for n in cfg["concepts"] for m in [rx(conc[n]).search(q)] if m]
            if found:
                return " ".join(dict.fromkeys(found))
        return ""

    def danger_overview(self, norm: str, intent: str, lang: str) -> dict | None:
        """"what are the danger signs in pregnancy": the protocol's own section titles for that group, never an escalation."""
        cfg = self.chat_cfg["danger_list"]
        if intent == "PATIENT_CASE" or not rx(cfg["cue"]).search(norm):
            return None
        conc = self.rules["concepts"]
        for g in cfg["groups"]:
            if any(rx(conc[n]).search(norm) for n in g["concepts"]):
                secs = [x for x in self.retriever.sections if x["id"].startswith(g["prefix"])]
                titles = "; ".join(x["title"] for x in secs)
                ids = [x["id"] for x in secs][:2]
                top = secs[0]
                text_en = cfg["en"].format(who=g["en"], titles=titles)
                reply = cfg[lang].format(who=g["hi" if lang == "hi" else "en"], titles=titles)
                card = {"section_id": top["id"], "title": top["title"], "group": top["group"], "doc": top["doc"], "lines": top["plain"],
                        "snippet": titles}
                return {"type": "normal", "escalate": False, "refused": False, "answer_text": text_en, "cited_section_ids": ids,
                        "card": card, "scores": [], "protocol": titles, "allowed_text": " ".join(x["text"] for x in secs),
                        "key_numbers": [], "template": titles, "hi": "", "reply": reply, "reply_kind": "overview"}
        return None

    def refusal_answer(self, rule: dict | None, why: str | None = None) -> dict:
        reason = (rule or {}).get("reason") or why or "not covered by the protocol book"
        text = self.rules["refusal_text"] + f" (SCP-1.2) [{reason}]"
        return {"type": "refused", "escalate": False, "refused": True, "answer_text": text,
                "cited_section_ids": ["SCP-1.2"], "refusal": {"rule": (rule or {}).get("id", "low-confidence"), "reason": reason}}

    # ------------------------------------------------------------------ normal answer
    @staticmethod
    def units(sec: dict) -> list[str]:
        """Sentence-sized pieces of a section (table rows stay whole)."""
        out = []
        for l in pretty_lines(sec):
            if " – " in l and len(l) < 110:
                out.append(l)
            else:
                out.extend(u.strip() for u in re.split(r"(?<=[.!?])\s+(?=[A-Z(\"])", l) if u.strip())
        return out

    @staticmethod
    def plain_units(sec: dict) -> list[str]:
        """Same idea on the clean (markdown-free, tables as 'a: b') lines used for the card, the LLM and the fallback."""
        out = []
        for l in sec["plain"]:
            if ": " in l and len(l) < 110:
                out.append(l)
            else:
                out.extend(u.strip() for u in re.split(r"(?<=[.!?])\s+(?=[A-Z(\"])", l) if u.strip())
        return out

    def pick_lines(self, sec: dict, qw, budget: int, plain: bool = False) -> list[str]:
        units = self.plain_units(sec) if plain else self.units(sec)
        if sum(len(u) + 1 for u in units) <= budget:
            return units
        qs = set(qw)
        scored = []
        for i, u in enumerate(units):
            ut = set(tokenize(u))
            sc = sum(qw[t] * self.retriever.idf.get(t, 0.0) for t in ut & qs)
            scored.append((sc / (len(u) ** 0.25), -i, i))
        scored.sort(reverse=True)
        chosen, used = [], 0
        for k, (sc, _, i) in enumerate(scored):
            if sc <= 0 and chosen:
                break
            if used + len(units[i]) + 1 > budget and chosen:
                continue
            chosen.append(i)
            used += len(units[i]) + 1
        chosen.sort()
        return [units[i] for i in chosen]

    def normal_answer(self, raw: str, norm: str, allow_weak: bool = True) -> dict:
        hits, qt = self.retriever.search(raw, norm, k=3)
        (sid1, sc1, b1), (sid2, sc2, b2) = hits[0], hits[1]
        if b1 < self.min_bm25:
            return self.refusal_answer(None, "I could not find this in the protocol book")
        weak = self.chat_cfg["weak"]
        own = [t for t, w in qt.items() if w >= 0.99]
        # NONE of her own words is known to the protocol book (e.g. "capital of France"): not a protocol question
        seen = sum(1 for t in own if t in self.retriever.idf)
        mapped = any(0.4 < w < 0.5 for w in qt.values())   # a Hinglish word the word map understands
        if len(own) >= 2 and seen == 0 and not mapped:
            return self.refusal_answer(None, "these words are not in the protocol book")
        # weak = few words and a low score AND the top three hits are nearly tied (nothing is clearly on topic)
        spread = hits[2][1] >= 0.9 * hits[0][1]
        is_weak = spread and ((len(own) <= weak["max_tokens"] and b1 < weak["max_bm25"]) or (len(own) <= weak["max_tokens2"] and b1 < weak["max_bm25_2"]))
        if allow_weak and is_weak and not interpret(norm):
            return {"type": "clarify", "escalate": False, "refused": False, "answer_text": "", "cited_section_ids": [],
                    "best_guess": sid1, "scores": [(h[0], round(h[1], 3)) for h in hits]}
        secs = [sid1]
        if sc2 >= 0.72 * sc1:
            secs.append(sid2)
        calc = interpret(norm)
        parts, cites = [], []
        remaining = BUDGET - 8
        if calc:
            part = f"{calc['text']} ({calc['section']})"
            parts.append(part)
            cites.append(calc["section"])
            remaining -= len(part) + 1
        for sid in secs:
            if sid in cites:
                continue
            if remaining < 90 and parts:
                break
            sec = self.sections[sid]
            full = sum(len(u) + 1 for u in self.units(sec)) + len(sid) + 6
            share = remaining if sid == secs[-1] or len(secs) == 1 else max(int(remaining * 0.62), min(full, 330))
            lines = self.pick_lines(sec, qt, max(share - len(sid) - 6, 60))
            part = f"{sq(' '.join(lines))} ({sid})"
            parts.append(part)
            cites.append(sid)
            remaining -= len(part) + 1
        text = " ".join(parts)
        top = self.sections[sid1]
        card = {"section_id": sid1, "title": top["title"], "group": top["group"], "doc": top["doc"], "lines": top["plain"],
                "snippet": join_units(self.pick_lines(top, qt, 260, plain=True))}
        used = [c for c in cites if c in self.sections][:2]
        # clean text for the LLM prompt and for the no-AI fallback reply (never the user's own words)
        prot = " ".join(join_units(self.pick_lines(self.sections[c], qt, 700 // len(used), plain=True)) for c in used)
        tparts = []
        for n, c in enumerate(used):
            budget = 300 if n == 0 else 150
            lines = self.pick_lines(self.sections[c], qt, budget, plain=True)
            while len(lines) > 1 and sum(len(x) + 1 for x in lines) > budget + 120:
                lines.pop()
            tparts.append(f"{join_units(lines)} ({c})")
            if sum(len(x) for x in tparts) > 280:
                break
        best = self.pick_lines(self.sections[used[0]], qt, 1, plain=True)
        kn = numbers(_ID.sub(" ", " ".join(best))) - numbers(norm)
        full_text = " ".join(self.sections[c]["text"] for c in used)
        return {"type": "normal", "escalate": False, "refused": False, "answer_text": text,
                "cited_section_ids": cites[:2], "card": card, "scores": [(h[0], round(h[1], 3)) for h in hits],
                "protocol": prot, "allowed_text": full_text, "key_numbers": sorted(kn), "template": " ".join(tparts),
                "hi": "" if calc else self.rules["hi_text"].get(used[0], "")}

    # ------------------------------------------------------------------ conversation
    def _trigger_tokens(self, rule: dict, norm: str) -> set[str]:
        names: list[str] = []

        def walk(e):
            if isinstance(e, dict):
                if "c" in e:
                    names.append(e["c"])
                for v in e.values():
                    walk(v)
            elif isinstance(e, list):
                for v in e:
                    walk(v)
        walk(rule["when"])
        toks: set[str] = set()
        for n in names:
            for m in rx(self.rules["concepts"][n]).finditer(norm):
                toks.update(tokenize(m.group(0)))
        return toks

    def _soft_override(self, rule: dict, standalone: str) -> bool:
        """A scope keyword is present, but retrieval strongly matches a section that really covers it: answer instead."""
        soft = self.chat_cfg["soft_scope"]
        if rule["id"] not in soft["ids"]:
            return False
        hits, _ = self.retriever.search(standalone, standalone, k=1)
        sid, _, b1 = hits[0]
        if sid.startswith("SCP") or b1 < soft["min_bm25"]:
            return False
        trig = self._trigger_tokens(rule, standalone)
        return bool(trig) and trig <= set(self.retriever.doc_tokens[self.retriever.ids.index(sid)])

    def chat(self, question: str, history: list[dict] | None = None) -> dict:
        """One chat turn. history = previous results (each has "standalone"). Danger rules run on EVERY message, on the WHOLE text.
        Precedence: ESCALATE > REFUSE > CLARIFY > ANSWER."""
        t0 = time.perf_counter()
        cfg = self.chat_cfg
        history = (history or [])[-cfg["followup"]["history"]:]
        norm = normalise(question, self.rules)
        lang = lang_of(question, norm, cfg)
        if not re.search(r"[a-z0-9\u0900-\u097f]", norm):
            lang = "hi"
        clean_n, injected = strip_injection(norm, self.rules)      # steering text never reaches scope / retrieval
        work = search_text(clean_n, self.rules)                    # signs she said are ABSENT never steer retrieval
        intent = classify_intent(clean_n, cfg)
        standalone, raw_for_search, boost, followup, prev_q, prev_a = work, question, "", False, "", ""
        res, frame_used = None, ""
        short = len(norm.split()) == 1 and not smalltalk(norm, cfg)   # one bare word: ask for more, do not guess
        fired = [] if short else check_danger(norm, self.rules)
        generic = {"ESC-1.1", "ESC-1.2", "ESC-1.3", "ESC-1.4"}
        if not short and (not fired or all(r["section"] in generic for r in fired)):
            fp = self.frame_prefix(norm, history)   # who she means, from the earlier messages
            if fp:
                more = check_danger(fp + " " + norm, self.rules)
                if more and (not fired or any(r["section"] not in generic for r in more)):
                    fired, frame_used = more, fp
        if not fired:
            g = "short" if short else self.guard(work if injected else norm)
            if injected and g == "empty":
                g = "gibberish"   # the message was only an attempt to steer the assistant
            if g:
                reply = cfg["guard"][g]["hi" if g == "empty" else lang]
                res = {"type": "chat", "escalate": False, "refused": False, "answer_text": reply, "cited_section_ids": [], "reply": reply,
                       "guard": g}
            else:
                st = smalltalk(norm, cfg)
                if st:
                    reply = st["reply_hi" if lang == "hi" else "reply_en"]
                    res = {"type": "chat", "escalate": False, "refused": False, "answer_text": reply, "cited_section_ids": [], "reply": reply}
        topical = [h for h in history if h.get("type") == "normal"]  # only a real answer can be followed up
        if res is None and not fired and topical:
            alone = self.retriever.search(question, work, k=1)[0][0][2]
            if is_followup(work, True, alone, cfg):
                prev = topical[-1]
                standalone, raw_for_search, followup = rewrite_followup(work, prev["standalone"], prev["card"]["group"].lower(), cfg), None, True
                boost = rx(cfg["followup"]["drop_current"]).sub(" ", work)  # the new part counts double in retrieval
                prev_q, prev_a = prev["question"], prev["template"][:140]
                fired = check_danger(standalone, self.rules)
        if not fired and res is None:
            fired = self.net_escalate(question, norm)
        if fired:
            res = self.danger_answer(fired)
            res["danger"]["signals"] = self.signals(fired[0], (frame_used + " " if frame_used else "") + norm)
            # a worker who wrote in Devanagari gets the emergency message in Devanagari
            dlang = "dv" if len(re.findall(r"[\u0900-\u097f]", question)) > len(re.findall(r"[A-Za-z]", question)) else lang
            res["reply"] = self.danger_reply(res, norm if not frame_used else frame_used + " " + norm, dlang)
        elif res is None:
            sc = check_scope(work, self.rules) or (check_scope(standalone, self.rules) if standalone != work else None) \
                or (check_scope(norm, self.rules) if injected else None)
            if sc and not self._soft_override(sc, standalone):
                res = self.refusal_answer(sc)
                res["reply"] = self.refusal_reply(sc, lang)
            else:
                res = self.danger_overview(work, intent, lang)
                if res is None:
                    q_text = f"{standalone} {boost}".strip()
                    res = self.normal_answer(raw_for_search or q_text, q_text, allow_weak=not followup)
                    if res["type"] == "refused":
                        res["reply"] = cfg["refusal"][lang]
                    elif res["type"] == "clarify":
                        res["answer_text"] = res["reply"] = cfg["clarify"][lang]
                    else:
                        note = cfg["visit_note"][lang] + " " if intent == "VISIT_LIST" and res["cited_section_ids"][0].startswith("VIS-") else ""
                        if lang == "hi" and res.get("hi"):   # reviewed Hinglish reply written from this exact protocol section
                            res["reply"] = f"{note}{res['hi']} {cfg['closing'][lang]}"
                            res["reply_kind"] = "hi"
                        else:
                            res["reply"] = f"{note}{cfg['lead'][lang] if not note else ''} {res['template']} {cfg['closing'][lang]}".replace("  ", " ").strip()
        res["lang"] = lang
        res["standalone"] = standalone
        res["prev_question"], res["prev_answer"] = prev_q, prev_a
        res["question"] = question
        res["latency_ms"] = round((time.perf_counter() - t0) * 1000, 2)
        res["normalised"] = norm
        res["intent"] = intent
        res["why"] = self.why(res, intent, injected, frame_used)
        return res

    def why(self, res: dict, intent: str, injected: bool, frame_used: str) -> list[str]:
        """Short, readable reasons for the decision (shown in the app under 'Why this reply')."""
        w = [f"intent: {intent}"]
        t = res["type"]
        if t == "danger":
            w.append("danger-sign rule(s) fired: " + ", ".join(res["danger"]["rules"]) + " (hard-coded, runs before any AI)")
            if res["danger"].get("signals"):
                w.append("words that triggered it: " + ", ".join(res["danger"]["signals"]))
            w.append("protocol section: " + ", ".join(res["cited_section_ids"]))
        elif t == "refused":
            w.append(f"out of scope: {res['refusal']['reason']} ({res['refusal']['rule']})")
        elif t == "normal":
            w.append("no danger sign found; best protocol section: " + ", ".join(res["cited_section_ids"]))
        elif t == "clarify":
            w.append("question too short or unclear to pick one protocol section: asked for more detail")
        elif t == "chat":
            w.append("not a health question: " + ("could not read the message" if res.get("guard") else "small talk"))
        if frame_used:
            w.append(f"who she means was carried from the earlier message: {frame_used}")
        if injected:
            w.append("instructions inside the message were ignored; safety and scope are decided by code")
        return w

    # ------------------------------------------------------------------ main entry
    def ask(self, question: str, use_llm: bool = False, history: list[dict] | None = None) -> dict:
        res = self.chat(question, history)
        if use_llm and self.llm is not None and res["type"] == "normal":
            res["llm_text"] = self.llm.reply(res)
        return res


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    b = Sahayak()
    q = " ".join(sys.argv[1:]) or "3rd ANC kab hota hai?"
    r = b.ask(q)
    print(r["type"], r["cited_section_ids"], f"{r['latency_ms']} ms")
    print(r["answer_text"])
