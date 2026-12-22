"""Protocol retrieval: BM25 keyword search (+ optional multilingual-e5-small embeddings) over the
107 leaf sections.  Every chunk carries its section ID, so every hit can be cited.

The phone app uses BM25 + the Hinglish query expansion only (small, fast, no extra model);
the laptop pipeline can add e5 embeddings (`use_embeddings=True`).
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

import numpy as np

from engine import load_rules, normalise, rx, SHARED

STOP = set("""
a an the is are was were be been to of in on at for and or if it its this that these those with as by from
hai hain ho hu hoon tha thi the ka ki ke ko se me mein par pe aur ya bhi hi to toh na nahi nhi kya kyun kyu
ek yeh ye wo woh is us un unka unki unke mera meri mere hamare tum aap main hum
raha rahi rahe karna kare kar karo karte karti karun karu karen kiya gaya gayi gaye hua hui hue
ab abhi kal aaj kuch koi sab bahut thoda zyada didi madam ji sir namaste ward
do dena de deni dete dein diya liya lena le sakte sakti sakta chahiye chahie
batao bataiye bataye pooch poochni thi baat ek
when how much many what which who where can should does do not no yes
""".split())


def stem(w: str) -> str:
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def tokenize(text: str) -> list[str]:
    toks = re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", text.lower())
    return [stem(t) for t in toks if t not in STOP]


class Retriever:
    def __init__(self, sections: list[dict] | None = None, rules: dict | None = None, use_embeddings: bool = False,
                 model_dir: str | None = None):
        self.rules = rules or load_rules()
        self.sections = sections or json.loads((SHARED / "sections.json").read_text(encoding="utf-8"))
        self.ids = [s["id"] for s in self.sections]
        self.by_id = {s["id"]: s for s in self.sections}
        # document = title (x2) + text + id words
        self.doc_tokens = [tokenize((s["title"] + " ") * 2 + s["text"] + " " + s["group"]) for s in self.sections]
        N = len(self.sections)
        df: dict[str, int] = {}
        for toks in self.doc_tokens:
            for t in set(toks):
                df[t] = df.get(t, 0) + 1
        self.idf = {t: math.log(1 + (N - n + 0.5) / (n + 0.5)) for t, n in df.items()}
        self.avgdl = sum(len(t) for t in self.doc_tokens) / N
        self.tf = []
        for toks in self.doc_tokens:
            d: dict[str, int] = {}
            for t in toks:
                d[t] = d.get(t, 0) + 1
            self.tf.append(d)
        self.emb = None
        self.model = None
        if use_embeddings:
            self._load_embeddings(model_dir)

    # ---------------------------------------------------------------- query building
    EXP_WEIGHT = 0.45  # words added by the Hinglish->English expansion count less than the user's own words

    def query_weights(self, raw: str, norm: str | None = None) -> dict[str, float]:
        norm = norm if norm is not None else normalise(raw, self.rules)
        own = tokenize(norm.replace("-", " ").replace("/", " "))
        extra = []
        for pat, words in self.rules["expansions"]:
            if rx(pat).search(norm):
                extra.append(words)
        # numbers that are only an age / duration ("3 saal", "2 din") are weak evidence: protocol sections rarely repeat them
        aged = set(re.findall(r"(\d+(?:\.\d+)?)\s*(?:saal|mahine|mahina|din|hafte|hafta|years?|months?|days?|weeks?|ghante)\b", norm))
        w: dict[str, float] = {}
        for t in own:
            w[t] = w.get(t, 0.0) + (0.35 if t in aged else 1.0)
        for t in tokenize(" ".join(extra)):
            if t not in w:
                w[t] = self.EXP_WEIGHT
        return w

    def query_tokens(self, raw: str, norm: str | None = None) -> list[str]:
        return list(self.query_weights(raw, norm))

    # ---------------------------------------------------------------- bm25
    def bm25(self, qw: dict[str, float], k1: float = 1.2, b: float = 0.75) -> np.ndarray:
        scores = np.zeros(len(self.sections))
        for i, tf in enumerate(self.tf):
            dl = len(self.doc_tokens[i])
            s = 0.0
            for t, wt in qw.items():
                f = tf.get(t)
                if not f:
                    continue
                s += wt * self.idf.get(t, 0.0) * (f * (k1 + 1)) / (f + k1 * (1 - b + b * dl / self.avgdl))
            scores[i] = s
        return scores

    # only real visit-list questions may land on VIS sections ("follow up", "due", "today" alone are ordinary words)
    VIS_WORDS = rx(r"\b(?:visit\s*list|due\s*list|list|overdue|priority|high\s*risk\s*member|due\s*(?:today|this\s*week)|aaj\s*(?:kiske|kis\s*ke|kaun)|kiske\s*ghar|kis\s*kis\s*ke\s*ghar|ghar\s*jan?a\s*hai|visit\s*kab)\b|\b(?:kis\s*ko|kisko|kiska|kiski|kiske|kaun|kaun\s*kaun|who|whom)\b.{0,25}\b(?:visit|jana|jaana|ghar|due|overdue|pending)\b|\b(?:visit|due|overdue)\b.{0,25}\b(?:kisko|kiska|kiske|kaun|who)\b")
    REF = re.compile(r"\b[A-Z]{2,4}-\d+\.\d+\b")

    def prior(self, norm: str) -> np.ndarray:
        """Document-type prior: visit-list rules only for list questions; ESC/SCP are for danger/refusal."""
        vis = bool(self.VIS_WORDS.search(norm))
        out = np.ones(len(self.sections))
        for i, s in enumerate(self.sections):
            if s["doc"] == "VIS" and not vis:
                out[i] = 0.55
            elif s["doc"] == "ESC":
                out[i] = 0.8
            elif s["doc"] == "SCP":
                out[i] = 0.6
        return out

    # ---------------------------------------------------------------- embeddings (laptop only)
    def _load_embeddings(self, model_dir):
        from sentence_transformers import SentenceTransformer
        root = Path(__file__).resolve().parents[2]
        path = model_dir or str(root / "models" / "intfloat__multilingual-e5-small")
        self.model = SentenceTransformer(path, device="cpu")
        docs = ["passage: " + s["title"] + ". " + s["text"] for s in self.sections]
        self.emb = self.model.encode(docs, normalize_embeddings=True, batch_size=16, show_progress_bar=False)

    def embed_scores(self, text: str) -> np.ndarray:
        q = self.model.encode(["query: " + text], normalize_embeddings=True, show_progress_bar=False)[0]
        return self.emb @ q

    # ---------------------------------------------------------------- search
    def search(self, raw: str, norm: str | None = None, k: int = 3, w_emb: float = 0.5):
        """Return (ranked list of (section_id, score, bm25_raw), query token weights)."""
        norm = norm if norm is not None else normalise(raw, self.rules)
        qw = self.query_weights(raw, norm)
        b = self.bm25(qw)
        bmax = b.max() if b.max() > 0 else 1.0
        score = b / bmax
        if self.emb is not None:
            e = self.embed_scores(norm + " " + " ".join(qw))
            e = (e - e.min()) / (e.max() - e.min() + 1e-9)
            score = (1 - w_emb) * score + w_emb * e
        score = score * self.prior(norm)
        # a visit-list rule that points at a content section ("NCD-2.1: BP and blood sugar every month"): use that section
        top = int(np.argmax(score))
        if self.sections[top]["doc"] == "VIS" and not self.VIS_WORDS.search(norm):
            for ref in self.REF.findall(self.sections[top]["text"]):
                j = self.ids.index(ref) if ref in self.by_id and ref in self.ids else -1
                if j >= 0 and self.sections[j]["doc"] != "VIS":
                    score[j] = max(score[j], score[top] * 1.01)
        order = np.argsort(-score, kind="stable")[:k]
        return [(self.ids[i], float(score[i]), float(b[i])) for i in order], qw
