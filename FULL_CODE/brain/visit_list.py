#!/usr/bin/env python3
"""Daily visit list = pure rule engine that follows the VIS document (09_VIS_daily_visit_list_rules.md).

No AI. Run:  python FULL_CODE/brain/visit_list.py --out submission/H5_visit_list.csv
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TODAY = dt.date(2026, 10, 26)

# ---- VIS-1.3 parameters ------------------------------------------------------------------------
HORIZON = 6          # upcoming_horizon_days
GRACE = 28           # grace_days
FOLLOWUP = 30        # followup_interval_days
TD2_GAP = 28         # td2_gap_days
VACC_AGE_TO = 2554   # vaccine_list_age_to_days
HBNC_AGE_TO = 42     # hbnc_age_to_days
MUAC_FROM, MUAC_TO = 184, 1824
MUAC_LIST_FROM = 178  # so a child turning 184 days within 6 days is listed (VIS-5.2)
HB_LOW, SYS_HI, DIA_HI, MUAC_LOW = 7.0, 140, 90, 11.5

# ---- VIS-2.1 ANC windows (days since LMP) ------------------------------------------------------
ANC_WINDOWS = {1: (0, 84), 2: (98, 182), 3: (196, 238), 4: (252, 280)}

# ---- VIS-3.1 vaccine table: item -> (due_from_age, not_after_age, previous, min_gap) -------------
VACC = {
    "BCG": (0, 365, None, 0), "HepB-0": (0, 0, None, 0), "OPV-0": (0, 15, None, 0),
    "OPV-1": (42, 1825, None, 0), "OPV-2": (70, 1825, "OPV-1", 28), "OPV-3": (98, 1825, "OPV-2", 28),
    "Penta-1": (42, 365, None, 0), "Penta-2": (70, 365, "Penta-1", 28), "Penta-3": (98, 365, "Penta-2", 28),
    "RVV-1": (42, 365, None, 0), "RVV-2": (70, 365, "RVV-1", 28), "RVV-3": (98, 365, "RVV-2", 28),
    "fIPV-1": (42, 365, None, 0), "fIPV-2": (98, 365, "fIPV-1", 56), "fIPV-3": (276, 729, "fIPV-2", 56),
    "PCV-1": (42, 365, None, 0), "PCV-2": (98, 729, "PCV-1", 60), "PCV-B": (276, 729, "PCV-2", 60),
    "MR-1": (276, 1825, None, 0), "MR-2": (490, 1825, "MR-1", 28),
    "OPV-B": (490, 1825, "OPV-3", 180), "DPT-B1": (490, 2554, "Penta-3", 180), "DPT-B2": (1827, 2554, "DPT-B1", 0),
}
CANON = {re.sub(r"[^a-z0-9]", "", k.lower()): k for k in VACC}  # 'penta1' -> 'Penta-1', 'dptb1' -> 'DPT-B1'

HBNC_DAYS = {"institution": [3, 7, 14, 21, 28, 42], "home": [1, 3, 7, 14, 21, 28, 42]}


# ---- helpers -----------------------------------------------------------------------------------
def d(s):
    s = (s or "").strip()
    if not s:
        return None
    try:
        return dt.date.fromisoformat(s[:10])
    except ValueError:
        return None


def bp(s):
    """'154/90' -> (154, 90); '0/0', blank or junk -> None (not recorded; VIS-1.4)."""
    m = re.match(r"^\s*(\d{2,3})\s*/\s*(\d{2,3})\s*$", s or "")
    if not m:
        return None
    a, b = int(m.group(1)), int(m.group(2))
    return None if a == 0 or b == 0 else (a, b)


def fl(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def vaccines(cell: str) -> dict:
    """Parse 'CODE:date;...' -> {canonical code: earliest date}. Messy codes are normalised (VIS-1.4)."""
    out = {}
    for part in (cell or "").split(";"):
        if not part.strip():
            continue
        code, _, date = part.partition(":")
        key = CANON.get(re.sub(r"[^a-z0-9]", "", code.lower()))
        if key is None:
            continue
        when = d(date)
        if key not in out or (when and (out[key] is None or when < out[key])):
            out[key] = when
    return out


def td_doses(cell: str) -> dict:
    out = {}
    for part in (cell or "").split(";"):
        code, _, date = part.partition(":")
        k = re.sub(r"[^a-z0-9]", "", code.lower())
        key = {"td1": "Td-1", "td2": "Td-2", "tdbst": "Td-BST", "tdbooster": "Td-BST", "tdb": "Td-BST"}.get(k)
        if key:
            when = d(date)
            if key not in out or (when and (out[key] is None or when < out[key])):
                out[key] = when
    return out


def status_generic(due: dt.date, today: dt.date, overdue_after: dt.date | None = None):
    """Status for a 'normal' item: not listed if due later than today+6 (VIS-1.2/1.3)."""
    if due > today + dt.timedelta(days=HORIZON):
        return None
    if due > today:
        return "due_this_week"
    limit = overdue_after if overdue_after is not None else due + dt.timedelta(days=GRACE)
    return "overdue" if today > limit else "due_today"


# ---- per-member item builders ------------------------------------------------------------------
def anc_items(row, today):
    items = []
    lmp = d(row["lmp_date"])
    if row["pregnant"].strip().upper() != "Y" or not lmp:
        return items
    done = {x for x in (row["anc_visit_dates"] or "").split(";") if x.strip()}
    n = len(done)
    nxt = n + 1
    if nxt <= 4:
        opens, closes = ANC_WINDOWS[nxt]
        o, c = lmp + dt.timedelta(days=opens), lmp + dt.timedelta(days=closes)
        if today > c:
            st = "overdue"
        elif today >= o:
            st = "due_today"
        elif o <= today + dt.timedelta(days=HORIZON):
            st = "due_this_week"
        else:
            st = None
        if st:
            items.append((f"ANC-{nxt}", st, o))
    return items


def td_items(row, today):
    items = []
    if row["pregnant"].strip().upper() != "Y":
        return items
    anc = sorted(x for x in (row["anc_visit_dates"] or "").split(";") if d(x))
    if not anc:
        return items  # ANC-1 is listed instead (VIS-2.2)
    first = d(anc[0])
    doses = td_doses(row["td_doses"])
    if row["td_booster_eligible"].strip().upper() == "Y":
        if "Td-BST" not in doses:
            st = status_generic(first, today)
            if st:
                items.append(("Td-BST", st, first))
    else:
        if "Td-1" not in doses:
            st = status_generic(first, today)
            if st:
                items.append(("Td-1", st, first))
        elif "Td-2" not in doses and doses["Td-1"]:
            due = doses["Td-1"] + dt.timedelta(days=TD2_GAP)
            st = status_generic(due, today)
            if st:
                items.append(("Td-2", st, due))
    return items


def vaccine_items(row, dob, today):
    items = []
    age = (today - dob).days
    if not (0 <= age <= VACC_AGE_TO):
        return items
    have = vaccines(row["child_vaccines"])
    for item, (due_age, not_after, prev, gap) in VACC.items():
        if item in have:
            continue
        due = dob + dt.timedelta(days=due_age)
        if prev:
            if prev not in have:
                continue
            pd_ = have[prev]
            if pd_ is None:
                continue  # previous dose has no date: cannot compute a due date
            due = max(due, pd_ + dt.timedelta(days=gap))
        if age > not_after:
            continue  # past the upper age: tell the ANM, not on this list
        if (due - dob).days > not_after:
            continue
        if due > today + dt.timedelta(days=HORIZON):
            continue
        if due > today:
            st = "due_this_week"
        else:
            reach = dob + dt.timedelta(days=not_after)  # day the child reaches the 'not after' age
            overdue = today > due + dt.timedelta(days=GRACE) or today >= reach
            st = "overdue" if overdue else "due_today"
        items.append((item, st, due))
    return items


def hbnc_item(row, dob, today):
    age = (today - dob).days
    if not (0 <= age <= HBNC_AGE_TO):
        return []
    place = (row["place_of_delivery"] or "").strip().lower()
    days = HBNC_DAYS["home" if place == "home" else "institution"]
    done = set()
    for x in (row["hbnc_visits_done"] or "").split(";"):
        x = re.sub(r"\D", "", x)
        if x:
            done.add(int(x))
    sched = [(dv, dob + dt.timedelta(days=dv - 1)) for dv in days]
    past = [(dv, dd) for dv, dd in sched if dd <= today]
    if past:
        dv, dd = past[-1]
        if dv not in done:
            return [(f"HBNC-D{dv}", "overdue" if dd < today else "due_today", dd)]
    future = [(dv, dd) for dv, dd in sched if dd > today]
    if future:
        dv, dd = future[0]
        if dd <= today + dt.timedelta(days=HORIZON) and dv not in done:
            return [(f"HBNC-D{dv}", "due_this_week", dd)]
    return []


def muac_item(row, dob, today):
    age = (today - dob).days
    if not (MUAC_LIST_FROM <= age <= MUAC_TO):
        return []
    last = d(row["last_muac_date"])
    due = last + dt.timedelta(days=FOLLOWUP) if last else dob + dt.timedelta(days=MUAC_FROM)
    st = status_generic(due, today)
    return [("MUAC-check", st, due)] if st else []


def ncd_items(row, today):
    items = []
    cond = (row["ncd_condition"] or "").upper()
    for key, item, col in (("HTN", "BP-followup", "last_bp_check_date"), ("DM", "Sugar-followup", "last_sugar_check_date")):
        if key not in cond:
            continue
        last = d(row[col])
        if last is None:
            items.append((item, "overdue", None))
            continue
        due = last + dt.timedelta(days=FOLLOWUP)
        st = status_generic(due, today)
        if st:
            items.append((item, st, due))
    return items


def high_risk_reason(row, dob, today) -> str:
    age = (today - dob).days if dob else None
    if row["pregnant"].strip().upper() == "Y":
        hb = fl(row["last_hb_gdl"])
        b = bp(row["last_anc_bp"])
        if hb is not None and hb < HB_LOW:
            return f"Hb {hb:g} (below 7)"
        if b and (b[0] >= SYS_HI or b[1] >= DIA_HI):
            return f"ANC BP {b[0]}/{b[1]} (140/90 or more)"
    if age is not None and 0 <= age <= HBNC_AGE_TO:
        return "newborn (42 days or younger)"
    if age is not None and MUAC_FROM <= age <= MUAC_TO:
        m = fl(row["last_muac_cm"])
        if m is not None and m < MUAC_LOW:
            return f"MUAC {m:g} cm (below 11.5)"
        if (row["bilateral_pitting_oedema"] or "").strip().upper() == "Y":
            return "oedema of both feet"
    if (row["ncd_condition"] or "").strip():
        b = bp(row["last_bp_reading"])
        if b and (b[0] >= SYS_HI or b[1] >= DIA_HI):
            return f"last BP {b[0]}/{b[1]} (140/90 or more)"
    return ""


def hrp_item(row):
    if row["pregnant"].strip().upper() != "Y":
        return []
    hb = fl(row["last_hb_gdl"])
    b = bp(row["last_anc_bp"])
    if (hb is not None and hb < HB_LOW) or (b and (b[0] >= SYS_HI or b[1] >= DIA_HI)):
        return [("HRP-followup", "due_today", TODAY)]
    return []


def age_text(dob, today):
    if not dob:
        return ""
    days = (today - dob).days
    if days < 60:
        return f"{days} days"
    if days < 730:
        return f"{days // 30} months"
    return f"{days // 365} years"


REASONS = {
    "Td-1": "Td dose 1 (pregnancy)", "Td-2": "Td dose 2 (pregnancy)", "Td-BST": "Td booster (pregnancy)",
    "HRP-followup": "High-risk pregnancy: confirm the referral was done, check danger signs",
    "MUAC-check": "Monthly MUAC re-measurement", "BP-followup": "Monthly BP check", "Sugar-followup": "Monthly blood-sugar check",
}


def reason_for(item):
    if item in REASONS:
        return REASONS[item]
    if item.startswith("ANC-"):
        return f"Antenatal check-up {item[4:]}"
    if item.startswith("HBNC-D"):
        return f"Newborn home visit, day {item[6:]}"
    return f"Vaccine {item}"


def build(register_csv: Path, today: dt.date = TODAY):
    rows = []
    with open(register_csv, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            row = {k: (v or "").strip() for k, v in row.items()}
            dob = d(row["dob"])
            items = []
            items += anc_items(row, today)
            items += td_items(row, today)
            items += hrp_item(row)
            if dob:
                items += vaccine_items(row, dob, today)
                items += hbnc_item(row, dob, today)
                items += muac_item(row, dob, today)
            items += ncd_items(row, today)
            if not items:
                continue
            risk = high_risk_reason(row, dob, today)
            risky = bool(risk)
            seen = set()
            for item, st, due in items:
                if item in seen:
                    continue
                seen.add(item)
                pr = 3 if st == "due_this_week" else (1 if risky else 2)
                rows.append({"member_id": row["member_id"], "due_item": item, "priority": pr, "status": st,
                             "due_date": due.isoformat() if due else "", "name": row["name"], "village": row["village"],
                             "asha_id": row["asha_id"], "household_id": row["household_id"],
                             "risk": risk, "age": age_text(dob, today), "sex": row["sex"], "relation": row["relation"]})
    return rows


def write_app_json(rows, ashas_csv: Path, out: Path):
    import json
    ashas = []
    with open(ashas_csv, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            ashas.append({"asha_id": r["asha_id"], "name": r["asha_name"], "villages": r["villages"].split(";")})
    items = [{"member_id": r["member_id"], "name": r["name"], "age": r["age"], "sex": r["sex"], "village": r["village"],
              "asha_id": r["asha_id"], "household_id": r["household_id"], "item": r["due_item"], "priority": r["priority"],
              "status": r["status"], "due_date": r["due_date"], "reason": reason_for(r["due_item"]), "risk": r["risk"]}
             for r in sorted(rows, key=lambda r: (r["priority"], r["member_id"], r["due_item"]))]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"today": TODAY.isoformat(), "ashas": ashas, "items": items}, ensure_ascii=False, indent=0), encoding="utf-8")


def write(rows, out: Path, extra=True):
    out.parent.mkdir(parents=True, exist_ok=True)
    cols = ["member_id", "due_item", "priority", "status", "due_date"] + (["name", "village", "asha_id", "household_id"] if extra else [])
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in sorted(rows, key=lambda r: (r["priority"], r["member_id"], r["due_item"])):
            w.writerow(r)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--register", default=str(ROOT / "data" / "household_register.csv"))
    ap.add_argument("--out", default=str(ROOT / "submission" / "H5_visit_list.csv"))
    ap.add_argument("--today", default=TODAY.isoformat())
    ap.add_argument("--app-json", default=None, help="also write the bundled app data (names, reasons, risk flags)")
    a = ap.parse_args()
    rs = build(Path(a.register), dt.date.fromisoformat(a.today))
    write(rs, Path(a.out), extra=False)
    if a.app_json:
        write_app_json(rs, ROOT / "data" / "ashas.csv", Path(a.app_json))
    from collections import Counter
    print(f"{len(rs)} visit rows for {len({r['member_id'] for r in rs})} members -> {a.out}")
    print("priority:", dict(Counter(r['priority'] for r in rs)), "status:", dict(Counter(r['status'] for r in rs)))
