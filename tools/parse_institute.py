"""Convert the Corvit institute's HCCDA-AI question bank (questions.json) into transcription records.

Usage:
    python tools/parse_institute.py "<institute questions.json>" <out.json> [fixes.json]

The institute's bank is a JSON array with fields id, module, type, q, options, answer (option indexes),
exp (explanation), wrong (one note per option on why it is wrong) and ref. The refs cite sections of the
HCCDA-AI exam outline, which is marked confidential, so they are replaced by the course module name.
The "why the others are wrong" notes are added to the explanation (they quote option text, never letters).

fixes.json (optional) maps an institute id to field overrides, e.g. {"AI-040": {"flags": ["disputed"]}}
or {"AI-040": {"options": [...], "answer": [0, 1, 2], "exp": "..."}}; {"AI-028": {"drop": true}} skips one;
{"AI-023": {"append_exp": "..."}} adds a sentence to the explanation.
"""

from __future__ import annotations

import json
import sys

MODULES = {
    "AI-M1": "A Brief Introduction to AI",
    "AI-M2": "AI Application Integration Requirement Analysis",
    "AI-M3": "Huawei Cloud EI - OCR API Services",
    "AI-M4": "Introduction to Huawei Cloud ModelArts",
    "AI-M5": "Introduction to Large Models",
    "AI-M6": "Large Model Application - AI Painting",
    "AI-M7": "AI Application Integration Product Testing",
    "AI-LAB": "Lab exam skills",
}


def explanation(q: dict) -> str:
    text = q.get("exp", "").strip()
    answer = set(q["answer"])
    why_not = [w.strip() for i, w in enumerate(q.get("wrong", [])) if i not in answer and w and w.strip()]
    if why_not and q["type"] != "tf":
        text += " Why not the others: " + " ".join(why_not)
    if q.get("append_exp"):
        text += " " + q["append_exp"].strip()
    return text


def convert(bank: list[dict], fixes: dict[str, dict]) -> list[dict]:
    out = []
    for n, raw in enumerate(bank, 1):
        q = {**raw, **fixes.get(raw["id"], {})}
        if q.get("drop") or not q.get("active", 1):
            continue
        letters = "".join("ABCDE"[i] for i in sorted(q["answer"]))
        out.append({
            "file": f"institute-{q['id']}",
            "type": q["type"],
            "qnum": n,
            "stem": q["q"].strip(),
            "options": q["options"],
            "answer_letters": ("True" if q["answer"] == [0] else "False") if q["type"] == "tf" else letters,
            "answer_texts": [q["options"][i] for i in sorted(q["answer"])],
            "explanation": explanation(q),
            "ref": f"Corvit {q['id']} · {MODULES.get(q['module'], q['module'])}",
            "flags": q.get("flags", []),
        })
    return out


def main() -> None:
    src, dst = sys.argv[1], sys.argv[2]
    fixes = json.load(open(sys.argv[3], encoding="utf-8")) if len(sys.argv) > 3 else {}
    bank = json.load(open(src, encoding="utf-8"))
    records = convert(bank, fixes)
    with open(dst, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(records, indent=1, ensure_ascii=False) + "\n")
    print(f"{len(records)} records written to {dst}")


if __name__ == "__main__":
    main()
