"""Conversation helpers (mirrored 1:1 in app/lib/src/brain/conversation.dart):
  small talk, language detection, follow-up rewriting, reply verification and the no-AI template reply.
Nothing here decides danger or scope.
"""
from __future__ import annotations

import re

from engine import rx
from retrieval import tokenize

DEVA = re.compile(r"[ऀ-ॿ]")


def is_hinglish(raw: str, norm: str, chat: dict) -> bool:
    return bool(DEVA.search(raw)) or bool(rx(chat["hinglish_markers"]).search(norm))


def lang_of(raw: str, norm: str, chat: dict) -> str:
    return "hi" if is_hinglish(raw, norm, chat) else "en"


# ------------------------------------------------------------------ small talk
def smalltalk(norm: str, chat: dict) -> dict | None:
    if len(norm.split()) > 7:
        return None
    for s in chat["smalltalk"]:
        if rx(s["pattern"]).search(norm):
            return s
    return None


# ------------------------------------------------------------------ follow-ups
def ordinal_of(norm: str, f: dict) -> int | None:
    m = rx(f["ordinal_digit"]).search(norm)
    if m:
        return int(m.group(1))
    for pat, n in f["ordinal_words"]:
        if rx(pat).search(norm):
            return n
    return None


def _swap_ordinal(prev: str, n: int, f: dict) -> str | None:
    suf = f["suffix"][str(n)]
    if rx(f["ordinal_digit"]).search(prev):
        return rx(f["ordinal_digit"]).sub(suf, prev, count=1)
    for pat, _ in f["ordinal_words"]:
        if rx(pat).search(prev):
            return rx(pat).sub(suf, prev, count=1)
    return None


def own_tokens(norm: str) -> list[str]:
    return tokenize(norm)


def is_followup(norm: str, has_history: bool, alone_bm25: float, chat: dict) -> bool:
    """History is used only for a short or dependent message; a full new question stands alone."""
    if not has_history:
        return False
    f = chat["followup"]
    n = len(own_tokens(norm))
    if n <= f["marker_max_tokens"] and (rx(f["marker_start"]).search(norm) or
                                        (rx(f["marker_anaphora"]).search(norm) and alone_bm25 < f["own_topic_bm25"])):
        return True
    return n <= f["short_max_tokens"] and alone_bm25 < f["short_max_bm25"]


def rewrite_followup(norm: str, prev_standalone: str, prev_title: str, chat: dict) -> str:
    """ONE standalone question: the follow-up plus the previous topic. An ordinal swaps into a short earlier question
    ("aur 4th?" -> "4th anc kab hota hai"); otherwise the previous section TITLE is the topic (never the old question)."""
    f = chat["followup"]
    n = ordinal_of(norm, f)
    if n is not None and len(prev_standalone.split()) <= f["swap_max_tokens"]:
        swapped = _swap_ordinal(prev_standalone, n, f)
        if swapped:
            return swapped
    cur = rx(f["drop_current"]).sub(" ", norm)
    return re.sub(r"\s+", " ", f"{cur} {prev_title}").strip()


# ------------------------------------------------------------------ reply checks
_NUM = re.compile(r"\d+(?:\.\d+)?")
_ID = re.compile(r"\b[A-Z]{2,4}-\d+\.\d+\b")


def numbers(t: str) -> set[str]:
    return set(_NUM.findall(t))


def clean_reply(t: str) -> str:
    t = t.replace("\\n", " ").replace("\\t", " ").replace("\\r", " ").replace("\\", " ")
    t = re.sub(r"[*#_`>|]+", " ", t)
    t = re.sub(r"<[^>]{0,20}>", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def looks_broken(t: str) -> bool:
    """Loops, junk and wrong-script output (the tiny model sometimes degenerates)."""
    if "\\" in t or re.search(r"[一-鿿぀-ヿ가-힯]", t):
        return True
    if re.search(r"(\S{1,4})\1{5,}", t):  # same short chunk repeated: nnnnnn, ababab
        return True
    if any(len(w) > 40 for w in t.split()):
        return True
    letters = sum(c.isalpha() for c in t)
    if len(t) and letters / len(t) < 0.6:
        return True
    words = t.lower().split()
    grams = [" ".join(words[i:i + 3]) for i in range(max(0, len(words) - 2))]
    if grams and max(grams.count(g) for g in set(grams)) > 2:
        return True
    return False


def _words(t: str) -> list[str]:
    return re.findall(r"[a-z0-9\u0900-\u097f]+", t.lower())


def _ngrams(w: list[str], n: int) -> set[str]:
    return {" ".join(w[i:i + n]) for i in range(max(0, len(w) - n + 1))}


def echoes(text: str, question: str, n: int = 4) -> bool:
    """The reply repeats the worker's own words instead of answering."""
    q, r = _words(question), _words(text)
    if len(q) >= n and _ngrams(q, n) & _ngrams(r, n):
        return True
    return bool(r) and len(q) >= 6 and sum(1 for w in r if w in set(q)) / len(r) > 0.6


def _content(t: str) -> set[str]:
    return {w for w in tokenize(t.replace("-", " ").replace("/", " ")) if len(w) >= 3 and not w.isdigit()}


def copies_example(text: str, protocol_text: str, question: str, examples: list[dict], n: int) -> bool:
    """The reply contains a run of n words copied from a worked example that is neither in the protocol text nor in the question."""
    r = _ngrams(_words(text), n)
    ok = _ngrams(_words(protocol_text), n) | _ngrams(_words(question), n)
    for e in examples:
        if (r & _ngrams(_words(e["answer"]), n)) - ok:
            return True
    return False


def verify_reply(text: str, protocol_text: str, question: str, key_numbers: set[str], cited_ids: list[str],
                 llm: dict, lang: str = "en") -> bool:
    """True only if the written reply is safe to show instead of the template answer."""
    if len(text) < llm["min_reply_chars"] or len(text) > llm["max_reply_chars"] or looks_broken(text):
        return False
    if DEVA.search(text):                              # we asked for Roman letters; Devanagari output was gibberish
        return False
    if len(re.findall(r"[.!?]", text)) < 1:            # not even one complete sentence
        return False
    if echoes(text, question):                         # parrots the question
        return False
    if len(_content(text) & _content(protocol_text)) < llm["min_grounded_words"]:   # not built from the protocol text
        return False
    allowed = numbers(protocol_text) | numbers(question)
    got = numbers(text)
    if not got <= allowed:                             # a number that is not in the protocol text (or the worker's own words)
        return False
    if key_numbers and not (got & key_numbers):        # dropped the key number
        return False
    if not set(_ID.findall(text)) <= set(cited_ids):
        return False
    # safety net #2: the AI must never reassure on a danger-sign topic ("common", "normal", "monitor", "wait")
    rs = rx(llm["reassure"])
    if rs.search(text) and (any(c.startswith("ESC") for c in cited_ids) or not rs.search(protocol_text + " " + question)):
        return False
    # language: Hinglish question -> Hinglish reply (and not the other way round)
    hits = len(rx(llm["hi_words"]).findall(text))
    if lang == "hi" and hits < 2:
        return False
    if lang == "en" and hits >= 4:
        return False
    if copies_example(text, protocol_text, question, llm["examples"], llm["copy_ngram"]):
        return False
    return True


# ------------------------------------------------------------------ prompt
def llm_messages(chat: dict, question: str, history: list[tuple[str, str]], protocol: str, lang: str) -> tuple[str, str]:
    """(system prompt, user message). The system prompt carries the style rules + 3 worked examples;
    history = short (question, answer) pairs, used for follow-ups only."""
    L = chat["llm"]
    shots = "".join(f"\n\nExample {i + 1}\nPROTOCOL TEXT: {e['protocol']}\nQuestion: {e['question']}\nAnswer: {e['answer']}"
                    for i, e in enumerate(L["examples"]))
    system = L["system"] + shots
    earlier = "".join(f"Earlier she asked: {q}\nYou answered: {a}\n" for q, a in history)
    return system, f"{earlier}PROTOCOL TEXT: {protocol[:L['max_protocol_chars']]}\nQuestion: {question}\nAnswer:"


# ------------------------------------------------------------------ intent
def classify_intent(norm: str, chat: dict) -> str:
    """VISIT_LIST / PATIENT_CASE / KNOWLEDGE / OTHER from linguistic cues only (deterministic, explainable)."""
    cfg = chat["intent"]
    if rx(cfg["visit"]).search(norm):
        return "VISIT_LIST"
    if rx(cfg["patient"]).search(norm):
        return "PATIENT_CASE"
    if rx(cfg["knowledge"]).search(norm):
        return "KNOWLEDGE"
    return "OTHER"
