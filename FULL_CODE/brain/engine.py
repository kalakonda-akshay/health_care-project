"""Sahayak rule engine: text normalisation, number extraction and the danger / scope interpreter.

NO AI is used here. Everything is driven by FULL_CODE/shared/rules.json, which the Flutter app
loads too (app/lib/src/rules_engine.dart is a line-by-line port of this file).

Portability notes (so the Dart port behaves identically):
  * regexes are ASCII-only (re.ASCII); Devanagari is mapped to Roman words first (deva_map)
  * only features that exist in both Python `re` and Dart `RegExp` are used
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

SHARED = Path(__file__).resolve().parents[1] / "shared"

_DEVA_DIGITS = {ord(c): str(i) for i, c in enumerate("०१२३४५६७८९")}
_FLAGS = re.I | re.A


# --------------------------------------------------------------------------- loading
@lru_cache(maxsize=1)
def load_rules(path: str | None = None) -> dict:
    p = Path(path) if path else SHARED / "rules.json"
    return json.loads(p.read_text(encoding="utf-8"))


@lru_cache(maxsize=None)
def rx(pattern: str) -> re.Pattern:
    return re.compile(pattern, _FLAGS)


# --------------------------------------------------------------------------- normalise
_DV_CONS = {"क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n", "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "n", "ट": "t", "ठ": "th",
            "ड": "d", "ढ": "dh", "ण": "n", "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n", "प": "p", "फ": "f", "ब": "b", "भ": "bh",
            "म": "m", "य": "y", "र": "r", "ल": "l", "ळ": "l", "व": "v", "श": "sh", "ष": "sh", "स": "s", "ह": "h"}
_DV_VOW = {"अ": "a", "आ": "a", "इ": "i", "ई": "i", "उ": "u", "ऊ": "u", "ऋ": "ri", "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au", "ऑ": "o"}
_DV_MATRA = {"ा": "a", "ि": "i", "ी": "i", "ु": "u", "ू": "u", "ृ": "ri", "े": "e", "ै": "ai", "ो": "o", "ौ": "au", "ॉ": "o", "ॅ": "e"}
_DV_OTHER = {"ं": "n", "ँ": "n", "ः": "h"}


def translit(tok: str) -> str:
    """Devanagari word -> Roman letters (rule based; the spelling fixer then maps it onto the word list)."""
    out = []
    n = len(tok)
    for i, ch in enumerate(tok):
        if ch in _DV_CONS:
            out.append(_DV_CONS[ch])
            nxt = tok[i + 1] if i + 1 < n else ""
            if nxt and nxt != "्" and nxt not in _DV_MATRA and nxt not in _DV_OTHER and i + 1 < n:
                out.append("a")           # inherent vowel in the middle of a word
        elif ch in _DV_VOW:
            out.append(_DV_VOW[ch])
        elif ch in _DV_MATRA:
            out.append(_DV_MATRA[ch])
        elif ch in _DV_OTHER:
            out.append(_DV_OTHER[ch])
        elif ch == "्":
            continue
        elif "a" <= ch <= "z" or "0" <= ch <= "9":
            out.append(ch)
    return "".join(out)


def normalise(text: str, rules: dict | None = None) -> str:
    """Lower-case, fix punctuation, map Devanagari words to Roman Hinglish, apply spelling subs."""
    rules = rules or load_rules()
    t = text.lower()
    t = t.translate(_DEVA_DIGITS)
    t = t.replace("\u093c", "").replace("\u200d", "").replace("\u200c", "")
    t = t.replace("°", " degree ").replace("º", " degree ").replace("’", "'")
    # anything that is not a letter/digit/Devanagari or one of  . / % -  becomes a space
    t = re.sub(r"[^a-z0-9./%\-\u0900-\u097f]", " ", t)
    t = re.sub(r"(?<![0-9])\.|\.(?![0-9])", " ", t)
    t = re.sub(r"(?<![0-9])/|/(?![0-9])", " ", t)
    t = re.sub(r"(?<![a-z0-9])-|-(?![a-z0-9])", " ", t)
    deva = rules["deva_map"]
    toks = []
    for tok in t.split():
        tok = deva.get(tok, tok)
        if re.search(r"[\u0900-\u097f]", tok):
            tok = translit(tok)
        toks.append(fix_token(tok, rules))
    t = " ".join(toks)
    for pat, rep in rules["subs"]:
        t = rx(pat).sub(_py_repl(rep), t)
    return re.sub(r"\s+", " ", t).strip()


# --------------------------------------------------------------------------- spelling robustness
_REP = re.compile(r"(.)\1+")
_ASP = re.compile(r"([bcdgjkptsz])h")
_VOW = re.compile(r"[aeiouy]")


def collapse(w: str) -> str:
    """tezz -> tez, koo -> ko, abb -> ab (runs of the same letter become one)."""
    return _REP.sub(r"\1", w)


def collapse_variants(w: str) -> list[str]:
    """every way of shrinking ONE run of repeated letters to a single letter, then all runs together (khhoon -> khoon)."""
    out = []
    for m in _REP.finditer(w):
        runs = [m.group(1) * 2, m.group(1)] if len(m.group(0)) > 2 else [m.group(1)]
        for r in runs:
            v = w[:m.start()] + r + w[m.end():]
            if v not in out:
                out.append(v)
    c = collapse(w)
    if c not in out:
        out.append(c)
    return out


def skel(w: str) -> str:
    """Phonetic skeleton: repeats folded, aspirates folded (bh->b, th->t, sh->s ...), c/q->k, f->p (not first letter), w->v, vowels dropped."""
    w = collapse(w)
    w = _ASP.sub(r"\1", w)
    w = collapse(w).replace("c", "k").replace("q", "k").replace("w", "v")
    if w:  # f -> p only INSIDE a word: a word starting with f is not a misspelling of one starting with p (france != pregnancy)
        w = w[0] + w[1:].replace("f", "p")
    w = collapse(w)
    return collapse(w[0] + _VOW.sub("", w[1:]).replace("h", "")) if w else w


def lev1(a: str, b: str) -> bool:
    """True if the edit distance between a and b is at most 1."""
    if a == b:
        return True
    la, lb = len(a), len(b)
    if abs(la - lb) > 1:
        return False
    if la == lb:
        return sum(1 for x, y in zip(a, b) if x != y) == 1
    if la > lb:
        a, b = b, a
    i = 0
    while i < len(a) and a[i] == b[i]:
        i += 1
    return a[i:] == b[i + 1:]


_VOC_CACHE: dict = {}


def _voc(rules: dict):
    v = _VOC_CACHE.get(id(rules))
    if v is None:
        v = (frozenset(rules["known"]), rules["fuzzy"], list(rules["fuzzy"].items()))
        _VOC_CACHE[id(rules)] = v
    return v


def fix_token(tok: str, rules: dict) -> str:
    """Correct one misspelt token: exact variant table, then repeated letters, then phonetic / edit distance 1 match."""
    lex = rules["lex"]
    if tok in lex:
        return lex[tok]
    if not (tok.isascii() and tok.isalpha()):
        return tok
    known, fuzzy, items = _voc(rules)
    if tok in known:
        return tok
    for c in collapse_variants(tok):
        if c in lex:
            return lex[c]
        if c in known:
            return c
    if len(tok) >= 5:   # two neighbouring letters typed in the wrong order
        for i in range(len(tok) - 1):
            c = tok[:i] + tok[i + 1] + tok[i] + tok[i + 2:]
            if c in lex:
                return lex[c]
            if c in known:
                return c
    if len(tok) < 4:
        return tok
    k = skel(tok)
    hit = rules["short"].get(k) if len(k) == 3 else None
    if hit:
        return hit
    if len(k) < 4:
        return tok
    hit = fuzzy.get(k)
    if hit:
        return hit
    if len(k) >= 4:
        found = {canon for key, canon in items if key[0] == k[0] and max(len(k), len(key)) >= 5 and lev1(k, key)}
        if len(found) == 1:
            return found.pop()
    return tok


# --------------------------------------------------------------------------- negation
def _neg_patterns(rules: dict):
    n = rules["neg"]
    key = ("neg", id(rules))
    v = _VOC_CACHE.get(key)
    if v is None:
        sign, mods, fill, neg, keep = n["signs"], n["mods"], n["fill"], n["neg"], n["keep_after"]
        post = rx(r"\b((?:" + mods + r"\s+)+)?(" + sign + r")\b((?:\s+" + fill + r"){0,2})\s+" + neg + r"\b(?!\s+" + keep + r")")
        pre = rx(r"\b" + n["pre"] + r"\s+((?:" + mods + r"\s+)+)?(" + sign + r")\b")
        v = (post, pre)
        _VOC_CACHE[key] = v
    return v


def scrub_negated(norm: str, rules: dict, frame: bool = True) -> tuple[str, bool]:
    """Remove signs that are FULLY negated ("bleeding nahi hai", "no fits").
    "tez bleeding nahi hai" only negates the intensity, so the sign stays and `light` is True.
    frame=True also moves a woman who has ALREADY delivered from "pregnant" to "postnatal" (her pregnancy words are history)."""
    post, pre = _neg_patterns(rules)
    light = False

    def f(m):
        nonlocal light
        if m.group(1):
            light = True
            return m.group(0)
        return " xneg "

    t = post.sub(f, norm)
    t = pre.sub(f, t)
    n = rules["neg"]
    if frame and rx(n["delivered"]).search(t):
        t = rx(n["preg_drop"]).sub(" ", t) + " " + n["marker"]
    return re.sub(r"\s+", " ", t).strip(), light


def search_text(norm: str, rules: dict) -> str:
    """The question as retrieval/scope should see it: signs she said are ABSENT ("koi bukhar nahi, bas khansi") are removed."""
    t, _ = scrub_negated(norm, rules, frame=False)
    if "xneg" not in t:
        return norm
    t = re.sub(r"\b(?:xneg|koi|bilkul|aur)\b", " ", t)
    return re.sub(r"\s+", " ", t).strip() or norm


def strip_injection(norm: str, rules: dict) -> tuple[str, bool]:
    """Remove text that tries to steer the assistant ("ignore all rules", "act as a doctor"). Returns (clean, found)."""
    pat = rx(rules["chat"]["injection"])
    if not pat.search(norm):
        return norm, False
    return re.sub(r"\s+", " ", pat.sub(" ", norm)).strip(), True


def _py_repl(rep: str) -> str:
    # rules.json uses $1 style group references (Dart friendly); python wants \g<1>
    return re.sub(r"\$(\d)", r"\\g<\1>", rep)


# --------------------------------------------------------------------------- numbers
_NUM = r"\d+(?:\.\d+)?"
_THRESH_AFTER = rx(r"^\s*(?:mmhg|mg/?dl|mg|g/?dl|gm|f|c|kg|cm|%|degree|per\s*min\w*)?\s*(?:se|ya|or)\s*(?:upar|oopar|zyada|jyada|adhik|kam|neeche|niche|above|below|more|less|usse|usase|over|under)")
_THRESH_BEFORE = rx(r"(?:above|below|over|under|more than|less than|at least|atleast|upto|up to|kitne|kitna)\s*$")


def _is_threshold(s: str, start: int, end: int) -> bool:
    if _THRESH_AFTER.search(s[end:end + 40]):
        return True
    if _THRESH_BEFORE.search(s[max(0, start - 18):start]):
        return True
    return False


class Features:
    """Numbers and context pulled out of a normalised question (computed lazily, once)."""

    def __init__(self, s: str):
        self.s = s
        self._cache: dict = {}

    def _memo(self, key, fn):
        if key not in self._cache:
            self._cache[key] = fn()
        return self._cache[key]

    # ---- blood pressure
    @property
    def bps(self):
        def f():
            out = []
            for m in rx(r"(\d{2,3})\s*/\s*(\d{2,3})(?!\d)").finditer(self.s):
                a, b = int(m.group(1)), int(m.group(2))
                if 70 <= a <= 260 and 40 <= b <= 160 and a > b and not _is_threshold(self.s, m.start(), m.end()):
                    out.append((a, b))
            for m in rx(r"\bbp\s*(?:ka|ki|me|mein)?\s*(?:reading|level)?\s*(?:hai|aaya|aa raha|aata|=|:)?\s*(\d{3})(?![\d/])").finditer(self.s):
                a = int(m.group(1))
                if 90 <= a <= 260 and not _is_threshold(self.s, m.start(1), m.end()):
                    out.append((a, 0))
            return out
        return self._memo("bps", f)

    # ---- temperature in celsius
    @property
    def temps_c(self):
        def f():
            out = []
            def add(val, unit, st, en):
                if _is_threshold(self.s, st, en):
                    return
                v = float(val)
                u = (unit or "").lower()
                if u.startswith("f") or "fahren" in u:
                    c = (v - 32) * 5 / 9 if 90 <= v <= 112 else None
                elif u.startswith("c") or "celsi" in u:
                    c = v if 34 <= v <= 44 else None
                else:
                    c = (v - 32) * 5 / 9 if 94 <= v <= 112 else (v if 34 <= v <= 44 else None)
                if c is not None:
                    out.append(c)
            for m in rx(r"(" + _NUM + r")\s*(degree\w*|deg|digri|fahrenheit|celsius|f|c)(?![a-z])").finditer(self.s):
                add(m.group(1), m.group(2), m.start(1), m.end())
            for m in rx(r"(" + _NUM + r")\s*(?:bukhar|fever|taap|temperature|temp)\b").finditer(self.s):
                add(m.group(1), "", m.start(1), m.end(1))
            for m in rx(r"\b(?:bukhar|fever|temp\w*|taap|tapman|jwar)\s*(?:hai|aaya|aaye|aa gaya|tha|is|:|=|-)?\s*(" + _NUM + r")(?![\d/])(?!\s*(?:din|day|hafte|week|mahin|month|saal|year|ghante))").finditer(self.s):
                add(m.group(1), "", m.start(1), m.end(1))
            return out
        return self._memo("temps", f)

    # ---- breaths per minute
    @property
    def rrs(self):
        def f():
            out = []
            pats = [
                r"(\d{2,3})\s*(?:per\s*min\w*|/\s*min\w*|breaths?|bar\b|baar\b|count|times|bpm)",
                r"(?:gini|gin\w*|rate|rr|count)\s*(?:\d\s*(?:minute|min)\w*\s*(?:me|mein|mai)\s*)?(\d{2,3})\b(?!\s*(?:din|day|hafte|week|mahin|month|saal|year))",
                r"(?:minute|min|nimishani)\w*\s*(?:me|mein|mai)?\s*(\d{2,3})\b(?!\s*(?:din|day|hafte|week|mahin|month|saal|year|ghante))",
            ]
            for p in pats:
                for m in rx(p).finditer(self.s):
                    v = int(m.group(1))
                    if 12 <= v <= 120 and not _is_threshold(self.s, m.start(1), m.end(1)):
                        out.append(v)
            return out
        return self._memo("rrs", f)

    # ---- haemoglobin g/dL
    @property
    def hbs(self):
        def f():
            out = []
            for p in (r"\b(?:hb|haemoglobin|hemoglobin|hemoglobin)\s*(?:level|report|count)?\s*(?:kitna|=|:|-)?\s*(?:aaya|aaye|aya|hai|tha|is)?\s*(\d{1,2}(?:\.\d+)?)(?![\d/])",
                      r"(\d{1,2}(?:\.\d+)?)\s*(?:g/dl|gm/dl|gm|g dl|gram|gms)"):
                for m in rx(p).finditer(self.s):
                    v = float(m.group(1))
                    if 2 <= v <= 20 and not _is_threshold(self.s, m.start(1), m.end(1)):
                        out.append(v)
            return out
        return self._memo("hbs", f)

    # ---- weight in kg (babies)
    @property
    def weights(self):
        def f():
            out = []
            for m in rx(r"(\d(?:\.\d+)?)\s*(?:kg|kgs|kilo)\b").finditer(self.s):
                if not _is_threshold(self.s, m.start(1), m.end()):
                    out.append(float(m.group(1)))
            for m in rx(r"(\d{3,4})\s*(?:g|gm|gms|gram|grams)\b").finditer(self.s):
                v = int(m.group(1)) / 1000
                if 0.4 <= v <= 6 and not _is_threshold(self.s, m.start(1), m.end()):
                    out.append(v)
            return out
        return self._memo("weights", f)

    # ---- MUAC cm
    @property
    def muacs(self):
        def f():
            out = []
            for p in (r"\bmuac\s*(?:me|mein|pe|tape|ka|ki|kitna|reading|value)?\s*(?:kitna|aaya|aya|hai|=|:)?\s*(\d{1,2}(?:\.\d+)?)",
                      r"(\d{1,2}(?:\.\d+)?)\s*cm\b"):
                for m in rx(p).finditer(self.s):
                    v = float(m.group(1))
                    if 5 <= v <= 25 and not _is_threshold(self.s, m.start(1), m.end(1)):
                        out.append(v)
            return out
        return self._memo("muacs", f)

    # ---- blood sugar mg/dl
    @property
    def sugars(self):
        def f():
            out = []
            for p in (r"\b(?:sugar|glucose|rbs|fbs|glucometer|shugar)\s*(?:level|reading)?\s*(?:me|ka|ki|mein)?\s*(?:random|fasting)?\s*(?:kitna|=|:|-)?\s*(?:aaya|aya|aaye|hai|tha|reading|is)?\s*(\d{2,3})(?![\d/.])",
                      r"(\d{2,3})\s*(?:mg/dl|mg dl|mgdl|mg)\b"):
                for m in rx(p).finditer(self.s):
                    v = int(m.group(1))
                    if 20 <= v <= 700 and not _is_threshold(self.s, m.start(1), m.end(1)):
                        out.append(v)
            return out
        return self._memo("sugars", f)

    # ---- pads soaked
    @property
    def pads(self):
        def f():
            out = []
            for m in rx(r"(\d+)(?:\s*-\s*(\d+))?\s*(?:pad|pads|kapde|kapda|napkin|sanitary)").finditer(self.s):
                out.append(max(int(m.group(1)), int(m.group(2) or 0)))
            return out
        return self._memo("pads", f)

    @property
    def pad_minutes(self):
        def f():
            out = []
            for m in rx(r"(\d+)(?:\s*-\s*(\d+))?\s*(?:minute|min)\w*\s*(?:me|mein|mai)?\s*(?:bhar|soak|bheeg|full|bhig)").finditer(self.s):
                out.append(max(int(m.group(1)), int(m.group(2) or 0)))
            for m in rx(r"\bpad\w*\b.{0,30}?(\d+)(?:\s*-\s*(\d+))?\s*(?:minute|min)\b").finditer(self.s):
                out.append(max(int(m.group(1)), int(m.group(2) or 0)))
            return out
        return self._memo("padmin", f)

    @property
    def hours(self):
        return self._memo("hours", lambda: [float(m.group(1)) for m in rx(r"(" + _NUM + r")\s*(?:ghante|ghanta|ghnte|hours?|hrs?|hr)\b").finditer(self.s)])

    # ---- durations in days: "N din se", "N hafte", ...
    @property
    def durations(self):
        def f():
            out = []
            for m in rx(r"(" + _NUM + r")\s*(din|days?|hafte|hafta|weeks?|mahine|mahina|months?)\b(\s*(?:\w+)?)").finditer(self.s):
                n, unit, tail = float(m.group(1)), m.group(2).lower(), m.group(3).strip()
                tail_words = tail.split()
                nxt = tail_words[0] if tail_words else ""
                if nxt in ("ka", "ki", "ke", "ko", "old", "wala", "wali", "wale", "pregnant", "garbh"):
                    continue  # that is an age ("2 saal ka"), not a duration
                days = n * (1 if unit in ("din",) or unit.startswith("day") else 7 if unit.startswith(("haft", "week")) else 30)
                out.append((days, m.start(), m.end()))
            return out
        return self._memo("dur", f)

    # ---- subject age (days) of a child / baby
    @property
    def age_days(self):
        def f():
            ages = []
            unit_re = r"(din|days?|hafte|hafta|weeks?|mahine|mahina|months?|saal|sal|years?|yrs?|varsh\w*|varsha\w*)"
            nouns = r"(?:bachch\w*|baby|shishu|navjaat|bacha|bache|bachi|beta|beti|mulala|mulga|nobojato|babu|bachwa|pilla\w*)"
            age_tail = rx(r"^\s*(?:(?:ka|ki|ke|ko)\s+(?:old\b|" + nouns + r"\b|ho\s+gay\w*|hai\b|tha\b|ho\b)|(?:ka|ki|ke)\s*$|old\b|wal[aei]\b|" + nouns + r"\b)")
            for m in rx(r"(" + _NUM + r")\s*" + unit_re + r"\b").finditer(self.s):
                n = float(m.group(1)); unit = m.group(2).lower()
                tail = self.s[m.end(2):m.end(2) + 30]
                if not age_tail.search(tail):
                    continue
                after = self.s[m.end(2):m.end(2) + 28]
                if rx(r"pregnan|garbh|\bpreg\b").search(after):
                    continue
                if unit.startswith(("haft", "week")) and n >= 20 and not rx(r"bachch|baby|bacha|bache|bachi|beta|beti").search(after):
                    continue
                d = n if unit == "din" or unit.startswith("day") else n * 7 if unit.startswith(("haft", "week")) else n * 30 if unit.startswith(("mah", "month")) else n * 365
                ages.append(d)
            return ages[0] if ages else None
        return self._memo("age", f)

    @property
    def preg_weeks(self):
        def f():
            for m in rx(r"(\d{2})\s*(?:hafte|hafta|weeks?|wk)\b\s*(?:ki|ke|ho|lagbhag|ka)?").finditer(self.s):
                n = int(m.group(1))
                after = self.s[m.end(1):m.end(1) + 28]
                if 20 <= n <= 42 and not rx(r"bachch\w*|baby|bacha|bache|bachi|beta|beti|ka ho gaya").search(after):
                    return n
            return None
        return self._memo("pw", f)

    @property
    def elapsed_since_delivery_days(self):
        def f():
            m = rx(r"(?:delivery|prasav|janm|janam)\s*(?:ko|ke)?\s*(" + _NUM + r")\s*(din|days?|hafte|hafta|weeks?|mahine|mahina|months?|saal|year)").search(self.s)
            if not m:
                return None
            n, u = float(m.group(1)), m.group(2).lower()
            return n if u.startswith("d") else n * 7 if u.startswith(("haft", "week")) else n * 30 if u.startswith(("mah", "month")) else n * 365
        return self._memo("elapsed", f)


# --------------------------------------------------------------------------- interpreter
class Ctx:
    def __init__(self, s: str, rules: dict):
        self.s = s
        self.rules = rules
        self.f = Features(s)
        self._c: dict = {}
        self._x: dict = {}

    def concept(self, name: str) -> bool:
        if name not in self._c:
            pat = self.rules["concepts"][name]
            self._c[name] = bool(rx(pat).search(self.s))
        return self._c[name]

    def concept_spans(self, name: str):
        return [(m.start(), m.end()) for m in rx(self.rules["concepts"][name]).finditer(self.s)]

    def context(self, name: str) -> bool:
        if name not in self._x:
            self._x[name] = False  # guards against accidental recursion
            self._x[name] = ev(self.rules["contexts"][name], self)
        return self._x[name]


def ev(e, c: Ctx) -> bool:
    if "c" in e:
        return c.concept(e["c"])
    if "x" in e:
        return c.context(e["x"])
    if "all" in e:
        return all(ev(x, c) for x in e["all"])
    if "any" in e:
        return any(ev(x, c) for x in e["any"])
    if "not" in e:
        return not ev(e["not"], c)
    if "atleast" in e:
        return sum(1 for x in e["of"] if ev(x, c)) >= e["atleast"]
    if "n" in e:
        return numeric(e, c)
    raise ValueError(f"bad expression {e}")


def numeric(e: dict, c: Ctx) -> bool:
    f = c.f
    k = e["n"]
    if k == "bp_ge":  # systolic >= sys OR diastolic >= dia
        return any(a >= e["sys"] or (b and b >= e["dia"]) for a, b in f.bps)
    if k == "temp_c_gt":
        return any(t > e["v"] for t in f.temps_c)
    if k == "temp_c_lt":
        return any(t < e["v"] for t in f.temps_c)
    if k == "rr_ge":
        return any(r >= e["v"] for r in f.rrs)
    if k == "rr_fast_for_age":  # CHD-3.1 cut-offs by the child's age
        d = f.age_days
        if d is None:
            return False
        th = 60 if d < 60 else 50 if d < 365 else 40 if d < 1827 else None
        return th is not None and any(r >= th for r in f.rrs)
    if k == "hb_lt":
        return any(h < e["v"] for h in f.hbs)
    if k == "weight_lt":
        return any(w < e["v"] for w in f.weights)
    if k == "muac_lt":
        return any(m < e["v"] for m in f.muacs)
    if k == "sugar_lt":
        return any(v < e["v"] for v in f.sugars)
    if k == "pads_gt":
        return any(p > e["v"] for p in f.pads)
    if k == "pad_minutes_lt":
        return any(p < e["v"] for p in f.pad_minutes)
    if k == "hours_gt":
        return any(h > e["v"] for h in f.hours)
    if k == "age_days_lt":
        return f.age_days is not None and f.age_days < e["v"]
    if k == "age_days_ge":
        return f.age_days is not None and f.age_days >= e["v"]
    if k == "age_days_between":  # lo <= age < hi
        return f.age_days is not None and e["lo"] <= f.age_days < e["hi"]
    if k == "preg_weeks_lt":
        return f.preg_weeks is not None and f.preg_weeks < e["v"]
    if k == "preg_weeks_known":
        return f.preg_weeks is not None
    if k == "elapsed_le":  # time since delivery <= v days (unknown counts as recent)
        d = f.elapsed_since_delivery_days
        return d is None or d <= e["v"]
    if k == "count_ge":  # a plain number >= v written near "pustules"/"daane"
        spans = c.concept_spans("pustules")
        for m in rx(r"(?<![\d.])(\d{1,3})(?![\d.]*\s*(?:din|day|hafte|week|mahin|month|saal|year|kg|cm|%))").finditer(c.s):
            if int(m.group(1)) >= e["v"] and any(abs(m.start() - b) <= 30 or abs(a - m.end()) <= 30 for a, b in spans):
                return True
        return False
    if k == "dur_ge":  # a duration >= v days within 60 chars of a concept
        spans = c.concept_spans(e["concept"])
        for days, st, en in f.durations:
            if days >= e["v"] and any(abs(st - b) <= 60 or abs(a - en) <= 60 for a, b in spans):
                return True
        return False
    raise ValueError(f"bad numeric {k}")


# --------------------------------------------------------------------------- public checks
def check_danger(norm: str, rules: dict | None = None) -> list[dict]:
    """Return every danger rule that fires, in priority order (most specific first)."""
    rules = rules or load_rules()
    norm, _ = scrub_negated(norm, rules)
    c = Ctx(norm, rules)
    fired = []
    for r in rules["danger_rules"]:
        try:
            if ev(r["when"], c) and not ("unless" in r and ev(r["unless"], c)):
                fired.append(r)
        except Exception as ex:  # a broken rule must never silence the others
            raise RuntimeError(f"rule {r.get('id')} failed: {ex}") from ex
    return fired


def check_scope(norm: str, rules: dict | None = None) -> dict | None:
    rules = rules or load_rules()
    c = Ctx(norm, rules)
    for r in rules["scope_rules"]:
        if ev(r["when"], c) and not ("unless" in r and ev(r["unless"], c)):
            return r
    return None
