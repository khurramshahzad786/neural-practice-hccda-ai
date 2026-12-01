"""Parse the teacher's HCCDA-AI practice questions + answer key into transcription records.

Usage:
    python tools/parse_teacher.py "<questions.pdf>" "<answer_key.pdf>" <out.json>

Each record carries the teacher's (unofficial) answer. The build script merges these
with identical questions from other sources and reports any answer disagreement.
"""

from __future__ import annotations

import json
import re
import sys

import pypdf

PART = re.compile(r"^Part (I|II|III)\b")
QSTART = re.compile(r"^(\d+)\.\s+(.*)")
OPTION = re.compile(r"^[^\w\s]?\s*([A-D])\.\s+(.*)")  # optional radio/checkbox glyph, then "A. text"
POINTS = re.compile(r"\s*\(\d+ points?\)\s*$")


def pdf_text(path: str) -> str:
    return "\n".join((p.extract_text() or "") for p in pypdf.PdfReader(path).pages)


def parse_questions(text: str) -> list[dict]:
    kind, cur, out = None, None, []
    for raw in text.splitlines():
        ln = raw.replace("⃝", "").strip()
        if not ln or ln.startswith(("Page ", "HUAWEI HCCDA")):
            continue
        p = PART.match(ln)
        if p:
            kind = {"I": "tf", "II": "single", "III": "multi"}[p.group(1)]
            continue
        if kind is None:
            continue
        o = OPTION.match(ln)
        if o and cur is not None:
            cur["options"].append(o.group(2).strip())
            continue
        q = QSTART.match(ln)
        if q:
            if cur:
                out.append(cur)
            cur = {"type": kind, "qnum": int(q.group(1)), "stem": q.group(2), "options": []}
            continue
        if cur is not None:
            if cur["options"]:
                cur["options"][-1] += " " + ln
            else:
                cur["stem"] += " " + ln
    if cur:
        out.append(cur)
    for r in out:
        r["stem"] = POINTS.sub("", re.sub(r"\s+", " ", r["stem"])).strip()
    return out


def parse_key(text: str) -> dict[tuple[str, int], str]:
    """Read the 'Quick Answer Table' (rows: TF#, ans, Single#, ans, Multi#, ans)."""
    table = text[text.find("Quick Answer Table"):text.find("Part I")]
    key: dict[tuple[str, int], str] = {}
    for line in table.splitlines():
        toks = re.findall(r"(\d+)\s+([A-D](?:,\s*[A-D])*)\*?", line.replace("∗", "*"))
        cols = ["tf", "single", "multi"] if len(toks) == 3 else ["single"]
        for (num, ans), col in zip(toks, cols):
            key[(col, int(num))] = ans.replace(",", "").replace(" ", "")
    return key


def main() -> int:
    qpdf, kpdf, out = sys.argv[1:4]
    questions = parse_questions(pdf_text(qpdf))
    key = parse_key(pdf_text(kpdf))
    records = []
    for q in questions:
        ans = key.get((q["type"], q["qnum"]))
        opts = q["options"]
        if q["type"] == "tf":
            letters = {"A": "True", "B": "False"}.get(ans or "")
            texts = [letters] if letters else []
            opts = ["True", "False"]
        else:
            letters = ans
            texts = [opts[ord(c) - 65] for c in ans] if ans and all(ord(c) - 65 < len(opts) for c in ans) else []
        records.append({
            "file": f"teacher-{q['type']}-{q['qnum']}",
            "type": q["type"], "qnum": q["qnum"], "stem": q["stem"], "options": opts,
            "answer_letters": letters, "answer_texts": texts,
            "flags": [] if texts else ["no_answer"],
        })
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(records, fh, ensure_ascii=False, indent=1)
    by_type = {t: sum(1 for r in records if r["type"] == t) for t in ("single", "multi", "tf")}
    print(f"questions={len(records)} by_type={by_type} key_entries={len(key)} "
          f"unanswered={[r['file'] for r in records if not r['answer_texts']]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
