"""Parse the practice bank in "HCCDA_AI_Preparation_Guide_and_Practice_Bank.docx".

Usage:
    python tools/parse_guide.py "<path to .docx>" [out.json]
    (default out: tools/transcriptions/guide/guide.json)

Question format in the document:
    Q01. [D1 – AI fundamentals] Stem ...           (multi-select stems say "Select TWO/THREE")
    A. option ... D. option
    Correct answer: B            (or "A, B, C")
    Explanation: ...
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import docx

QSTART = re.compile(r"^Q(\d+)\.\s*\[([^\]]+)\]\s*(.*)")
OPTION = re.compile(r"^([A-F])\.\s+(.*)")
ANSWER = re.compile(r"^Correct answer:\s*([A-F](?:\s*,\s*[A-F])*)\s*$")
EXPLAIN = re.compile(r"^Explanation:\s*(.*)")
TF_OPTIONS = {("true", "false")}
# Same question (same answer) already in the bank from another source; left out to keep the bank unique.
DUPLICATES = {4: "Scribd Practice Set, set 1 Q1 (purpose of an activation function)"}


def parse(lines: list[str]) -> list[dict]:
    out, cur = [], None
    for ln in lines:
        q = QSTART.match(ln)
        if q:
            if cur:
                out.append(cur)
            cur = {"qnum": int(q.group(1)), "domain": q.group(2).strip(), "stem": q.group(3).strip(),
                   "options": [], "letters": None, "explanation": ""}
            continue
        if cur is None:
            continue
        if (o := OPTION.match(ln)) and cur["letters"] is None:
            cur["options"].append(o.group(2).strip())
        elif a := ANSWER.match(ln):
            cur["letters"] = re.sub(r"[\s,]", "", a.group(1))
        elif e := EXPLAIN.match(ln):
            cur["explanation"] = e.group(1).strip()
            out.append(cur)
            cur = None
    if cur:
        out.append(cur)
    return out


def main() -> int:
    src = sys.argv[1]
    dest = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parent / "transcriptions" / "guide" / "guide.json"
    lines = [p.text.strip() for p in docx.Document(src).paragraphs if p.text.strip()]
    records, problems = [], []
    skipped = []
    for q in parse(lines):
        if q["qnum"] in DUPLICATES:
            skipped.append(f"Q{q['qnum']:02d} duplicate of {DUPLICATES[q['qnum']]}")
            continue
        opts, letters = q["options"], q["letters"]
        if not letters or any(ord(c) - 65 >= len(opts) for c in letters):
            problems.append(f"Q{q['qnum']:02d}: answer {letters!r} does not fit {len(opts)} options")
            continue
        is_tf = tuple(o.lower() for o in opts) in TF_OPTIONS
        qtype = "tf" if is_tf else ("multi" if len(letters) > 1 else "single")
        texts = [opts[ord(c) - 65] for c in letters]
        records.append({
            "file": f"guide-Q{q['qnum']:02d}", "type": qtype, "qnum": q["qnum"], "stem": q["stem"],
            "options": ["True", "False"] if is_tf else opts,
            "answer_letters": texts[0] if is_tf else letters, "answer_texts": texts,
            "explanation": q["explanation"], "ref": f"Preparation Guide Q{q['qnum']:02d} · {q['domain']}",
            "flags": [],
        })
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(records, ensure_ascii=False, indent=1), encoding="utf-8")
    by_type = {t: sum(r["type"] == t for r in records) for t in ("single", "multi", "tf")}
    print(f"records={len(records)} by_type={by_type} skipped={skipped} problems={problems}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
