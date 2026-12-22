"""Small deterministic helpers that apply a protocol table or formula to numbers in the question.

No AI. Each helper only applies a rule that is written in the protocol (and says which section):
  * EDD  = LMP + 280 days                      (ANC-1.1)
  * Hb class by trimester                      (ANC-3.1 table, ANC-3.2 action)
  * MUAC class                                 (NUT-1.2 table, NUT-2.2 / NUT-2.3 action)
"""
from __future__ import annotations

import datetime as dt
import re

from engine import Features, rx

MONTHS = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12}
MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
EDD_WORDS = rx(r"\b(?:edd|lmp|mahwari|maahwari|aakhiri|last\s*period|last\s*menstrual|due\s*date|delivery\s*(?:ki\s*)?(?:date|tareekh)|tareekh|expected\s*date)\b")


def find_date(s: str):
    m = rx(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b").search(s)
    if m:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    m = rx(r"\b(\d{1,2})\s*(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s*(\d{4})\b").search(s)
    if m:
        return dt.date(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1)))
    m = rx(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b").search(s)
    if m:
        d, mo = int(m.group(1)), int(m.group(2))
        if mo > 12:
            d, mo = mo, d
        return dt.date(int(m.group(3)), mo, d)
    return None


def fmt(d: dt.date) -> str:
    return f"{d.isoformat()} ({d.day} {MONTH_NAMES[d.month - 1][:3]} {d.year})"


def edd(norm: str):
    if not EDD_WORDS.search(norm):
        return None
    try:
        lmp = find_date(norm)
    except ValueError:
        return None
    if not lmp:
        return None
    e = lmp + dt.timedelta(days=280)
    return {"section": "ANC-1.1",
            "text": f"LMP {fmt(lmp)} + 280 days = EDD {fmt(e)}. In the Chandrapuri register the EDD is always LMP + 280 days."}


def preg_trimester(norm: str, f: Features):
    """1, 2 or 3 from '5 mahine' / '32 hafte' style text (or None)."""
    if f.preg_weeks is not None:
        w = f.preg_weeks
        return 1 if w < 14 else 2 if w < 28 else 3
    age_tail = rx(r"^\s*(?:ka|ki|ke|ko)\s+(?:bachch\w*|baby|beta|beti|ho\s+gay\w*)")
    for m in rx(r"\b(\d{1,2})(?:th)?\s*(mahin\w*|month\w*)\b").finditer(norm):
        n = int(m.group(1))
        if 1 <= n <= 9 and not age_tail.search(norm[m.end():m.end() + 24]):
            return 1 if n <= 3 else 2 if n <= 6 else 3
    return None


ANAEMIA = {  # (trimester group) -> list of (lower bound inclusive, class, range text)
    "13": [(11.0, "no anaemia", "11.0 or more"), (10.0, "mild anaemia", "10.0–10.9"), (7.0, "moderate anaemia", "7.0–9.9")],
    "2": [(10.5, "no anaemia", "10.5 or more"), (9.5, "mild anaemia", "9.5–10.4"), (7.0, "moderate anaemia", "7.0–9.4")],
}


def anaemia(norm: str, f: Features):
    if not f.hbs:
        return None
    hb = f.hbs[0]
    tri = preg_trimester(norm, f)
    if tri is None or hb < 7:
        return None
    key = "2" if tri == 2 else "13"
    cls, rng = "severe anaemia", "below 7.0"
    for lo, c, r in ANAEMIA[key]:
        if hb >= lo:
            cls, rng = c, r
            break
    ordinal = {1: "1st", 2: "2nd", 3: "3rd"}[tri]
    text = f"Hb {hb:g} g/dL in the {ordinal} trimester = {cls} ({rng} g/dL)."
    if cls in ("mild anaemia", "moderate anaemia"):
        text += " Treatment as advised by the ANM/MO: 2 Red IFA tablets daily for 1 month, then re-test Hb; if not improved, refer to the FRU/District Hospital (ANC-3.2)."
    return {"section": "ANC-3.1", "text": text}


def muac(norm: str, f: Features):
    if not f.muacs or not rx(r"\b(?:muac|tape|baanh)\b").search(norm):
        return None
    v = f.muacs[0]
    if v < 11.5:
        text = (f"MUAC {v:g} cm is below 11.5 cm = severe acute malnutrition (SAM), red on the tape. If the child is alert, has no oedema and no other "
                "complication: take to the ANM/CHO/Medical Officer for a medical check and appetite test (NUT-2.2); any complication means refer immediately to the NRC (NUT-2.1).")
        return {"section": "NUT-1.2", "text": text}
    if v < 12.5:
        text = (f"MUAC {v:g} cm = moderate acute malnutrition (MAM), 11.5–12.4 cm, yellow on the tape. Counsel on feeding, supplementary nutrition from the "
                "Anganwadi centre, check for illness and immunisation, re-measure MUAC every month (NUT-2.3).")
        return {"section": "NUT-1.2", "text": text}
    return {"section": "NUT-1.2", "text": f"MUAC {v:g} cm is 12.5 cm or more = no acute malnutrition, green on the tape."}


def interpret(norm: str):
    """First helper that applies (or None)."""
    f = Features(norm)
    for fn in (edd, anaemia, muac):
        try:
            r = fn(norm) if fn is edd else fn(norm, f)
        except Exception:
            r = None
        if r:
            return r
    return None
