"""Parse single/multi/true-false questions from the Scribd "Huawei HCCDA AI" PDF.

Usage:
    python tools/parse_scribd.py "<path to 929295920-huawei-ai.pdf>" <out.json>

The PDF has no answer key, so every record is written with "answer_letters": null.
Answers are added separately (tools/transcriptions/scribd/answers.json).
Fill-in-the-blank and matching questions are skipped (the app has no format for them).
"""

from __future__ import annotations

import json
import re
import sys

import pypdf

SECTION = re.compile(r"^(Single-choice|Multiple-choice|Fill-in-the-blank|Match/Drag|True/False)", re.I)
QSTART = re.compile(r"^Q(\d+)\.\s*(.*)")
OPTION = re.compile(r"^([◯☐])\s*(.*)")  # ◯ single/tf, ☐ multi


def parse(text: str) -> tuple[list[dict], dict]:
    lines = [ln.strip() for ln in text.splitlines()]
    kind = None
    set_no = 0
    records, skipped = [], {"fill_in_blank": 0, "matching": 0}
    cur = None

    def flush():
        nonlocal cur
        if cur:
            records.append(cur)
        cur = None

    for ln in lines:
        if not ln:
            continue
        m = SECTION.match(ln)
        if m:
            flush()
            name = m.group(1).lower()
            if name.startswith("single"):
                kind = "single"
                set_no += 1  # each of the two 60-question sets starts with single-choice
            elif name.startswith("multiple"):
                kind = "multi"
            elif name.startswith("fill"):
                kind = "fill"
            elif name.startswith("match"):
                kind = "match"
            else:
                kind = "tf"
            continue
        if kind in ("fill", "match"):
            if kind == "fill" and QSTART.match(ln):
                skipped["fill_in_blank"] += 1
            continue
        q = QSTART.match(ln)
        if q:
            flush()
            cur = {"set": set_no, "qnum": int(q.group(1)), "type": kind, "stem": q.group(2), "options": []}
            continue
        o = OPTION.match(ln)
        if o and cur is not None:
            cur["options"].append(o.group(2).strip())
            continue
        if cur is not None:  # continuation line of stem or last option
            if cur["options"]:
                cur["options"][-1] += " " + ln
            else:
                cur["stem"] += " " + ln
    flush()
    return records, skipped


# PDF text extraction merged these option lines; split them back (verified against the PDF page).
OPTION_SPLITS = {
    (1, 12): ("Offering a tool for automated machine learning (AutoML) Providing infrastructure for building a website",
              ["Offering a tool for automated machine learning (AutoML)", "Providing infrastructure for building a website"]),
}


def main() -> int:
    pdf, out = sys.argv[1], sys.argv[2]
    text = "\n".join((p.extract_text() or "") for p in pypdf.PdfReader(pdf).pages)
    records, skipped = parse(text)
    result = []
    for r in records:
        fix = OPTION_SPLITS.get((r["set"], r["qnum"]))
        if fix:
            merged, parts = fix
            norm_opts = [re.sub(r"\s+", " ", o).strip() for o in r["options"]]
            if merged in norm_opts:
                i = norm_opts.index(merged)
                r["options"] = norm_opts[:i] + parts + norm_opts[i + 1:]
        flags = []
        if r["type"] == "tf":
            r["options"] = ["True", "False"]
        elif len(r["options"]) != 4:
            flags.append(f"option_count_{len(r['options'])}")
        result.append({
            "file": f"scribd-set{r['set']}-Q{r['qnum']}",
            "type": r["type"],
            "qnum": r["qnum"],
            "stem": re.sub(r"\s+", " ", r["stem"]).strip(),
            "options": [re.sub(r"\s+", " ", o).strip() for o in r["options"]],
            "answer_letters": None,
            "answer_texts": [],
            "flags": flags,
        })
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=1)
    by_type = {t: sum(1 for r in result if r["type"] == t) for t in ("single", "multi", "tf")}
    print(f"parsed={len(result)} by_type={by_type} skipped={skipped} "
          f"flagged={[r['file'] + ':' + ','.join(r['flags']) for r in result if r['flags']]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
