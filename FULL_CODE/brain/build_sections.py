#!/usr/bin/env python3
"""Chunk the 9 protocol markdown files into leaf sections (one chunk per '### XXX-n.n').

Output: FULL_CODE/shared/sections.json  (bundled into the Android app too).
Every chunk carries its own citation ID, so retrieval can never return text without a source.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROTO_DIR = ROOT / "data" / "protocols"
OUT = ROOT / "FULL_CODE" / "shared" / "sections.json"

H_GROUP = re.compile(r"^##\s+([A-Z]+-\d+)\s+(.*)$")
H_LEAF = re.compile(r"^###\s+([A-Z]+-\d+\.\d+)\s+(.*)$")


def clean(line: str) -> str:
    line = line.replace("**", "").replace("*", "").replace("`", "")
    line = re.sub(r"\s+", " ", line).strip()
    return line


def plain_lines(sec: dict) -> list[str]:
    """Clean reading lines: no markdown, table rows as 'first cell: the rest', table headers dropped."""
    hdr_idx = set(sec.get("_hdr", []))
    headers = {}
    out = []
    for i, l in enumerate(sec["lines"]):
        if l.startswith("|"):
            cells = [c.strip() for c in l.strip("|").split("|")]
            if i in hdr_idx:
                headers = cells
                continue
            if len(cells) >= 3 and len(headers) == len(cells):
                out.append(f"{cells[0]}: " + ", ".join(f"{h}: {c}" for h, c in zip(headers[1:], cells[1:])))
            else:
                out.append(f"{cells[0]}: " + ", ".join(cells[1:]))
        else:
            out.append(l)
    return out


def key_facts(plain: list[str], limit: int = 260) -> str:
    """A short clean key-facts line: the first sentences of the section, numbers exactly as written."""
    out = ""
    for l in plain:
        parts = [l] if (": " in l and len(l) < 110) else re.split(r"(?<=[.!?])\s+(?=[A-Z(])", l)
        for u in parts:
            u = u.strip()
            if not u:
                continue
            if out and len(out) + len(u) + 1 > limit:
                return out
            out = u if not out else out + (" " if out[-1] in ".!?" else "; ") + u
    return out


def build():
    sections = []
    for f in sorted(PROTO_DIR.glob("*.md")):
        doc = f.name.split("_")[1]
        group_id = group_title = None
        cur = None
        for raw in f.read_text(encoding="utf-8").splitlines():
            if raw.startswith("## Sources"):
                cur = None
                break
            m = H_GROUP.match(raw)
            if m:
                group_id, group_title = m.group(1), m.group(2).strip()
                cur = None
                continue
            m = H_LEAF.match(raw)
            if m:
                cur = {"id": m.group(1), "doc": doc, "group": group_title,
                       "title": m.group(2).strip(), "lines": []}
                sections.append(cur)
                continue
            if cur is not None and raw.strip():
                # skip markdown table separator rows
                if re.fullmatch(r"\|[\s:\-|]+\|", raw.strip()):
                    cur.setdefault("_hdr", []).append(len(cur["lines"]) - 1)  # the row just before a separator is a table header
                    continue
                cur["lines"].append(clean(raw))
    for s in sections:
        s["lines"] = [l.lstrip("- ").strip() if l.startswith("- ") else l for l in s["lines"]]
        s["text"] = "\n".join(s["lines"])
        s["plain"] = plain_lines(s)
        s["key"] = key_facts(s["plain"])
        s.pop("_hdr", None)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(sections, ensure_ascii=False, indent=1), encoding="utf-8")
    return sections


if __name__ == "__main__":
    secs = build()
    print(f"{len(secs)} leaf sections written to {OUT}")
    if len(secs) != 107:
        print("WARNING: expected 107 sections", file=sys.stderr)
