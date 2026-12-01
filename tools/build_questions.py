"""Merge per-screenshot transcriptions into a de-duplicated question bank.

Usage:
    python tools/build_questions.py <dir with *.json transcription batches>

Writes (project root):
    questions.json         - the bank the Streamlit app loads
    QUESTIONS.md           - human-readable list of unique questions + answers
    tools/build_report.md  - duplicates, answer conflicts, unresolved items

Duplicate detection: same type + (exact normalized stem and option set) OR
(fuzzy stem >= STEM_RATIO, or one stem contains the other when cropped) with
matching option sets. Option order is ignored. The correct answer is stored as
option text and resolved by majority vote over every screenshot of the question.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STEM_RATIO = 0.90
OPT_RATIO = 0.88
DEFAULT_POINTS = {"single": 3, "multi": 4, "tf": 3}
QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-"})


def norm(text: str) -> str:
    text = text.translate(QUOTES).lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def ratio(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio()


def options_match(a: list[str], b: list[str]) -> bool:
    if len(a) != len(b):
        return False
    remaining = list(b)
    for opt in a:
        best = max(remaining, key=lambda o: ratio(opt, o))
        if opt != best and ratio(opt, best) < OPT_RATIO:
            return False
        remaining.remove(best)
    return True


def stems_match(a: str, b: str, cropped: bool) -> bool:
    if a == b or ratio(a, b) >= STEM_RATIO:
        return True
    shorter, longer = sorted((a, b), key=len)
    return cropped and len(shorter) >= 25 and shorter in longer


def load_records(src: Path) -> list[dict]:
    records = []
    for path in sorted(src.glob("*.json")):
        for rec in json.loads(path.read_text(encoding="utf-8")):
            rec["_batch"] = path.stem
            records.append(rec)
    return records


def tf_normalize(rec: dict) -> None:
    rec["options"] = ["True", "False"]
    ans = (rec.get("answer_letters") or "").strip().lower()
    if ans in ("true", "a", "t"):
        rec["answer_texts"] = ["True"]
    elif ans in ("false", "b", "f"):
        rec["answer_texts"] = ["False"]
    else:
        rec["answer_texts"] = []


def answer_key(rec: dict) -> frozenset[str] | None:
    texts = rec.get("answer_texts") or []
    if not rec.get("answer_letters") or not texts:
        return None
    return frozenset(norm(t) for t in texts)


def group_records(records: list[dict]) -> list[list[dict]]:
    groups: list[dict] = []  # {"type", "stem", "opts", "members"}
    for rec in records:
        if rec.get("type") not in ("single", "multi", "tf") or not rec.get("stem"):
            continue
        if rec["type"] == "tf":
            tf_normalize(rec)
        stem = norm(rec["stem"])
        opts = sorted(norm(o) for o in rec["options"])
        cropped = bool({"cropped_stem", "cropped_options"} & set(rec.get("flags", [])))
        target = None
        for g in groups:
            if g["type"] != rec["type"]:
                continue
            if stems_match(stem, g["stem"], cropped or g["cropped"]) and (
                rec["type"] == "tf" or options_match(opts, g["opts"])
            ):
                target = g
                break
        if target is None:
            groups.append({"type": rec["type"], "stem": stem, "opts": opts, "cropped": cropped, "members": [rec]})
        else:
            target["members"].append(rec)
            # prefer the longest, uncropped stem as the group's reference
            if len(stem) > len(target["stem"]) and not cropped:
                target["stem"], target["opts"], target["cropped"] = stem, opts, False
    return [g["members"] for g in groups]


def pick_representative(members: list[dict], winner: frozenset[str]) -> dict:
    def quality(r: dict) -> tuple:
        flags = set(r.get("flags", []))
        return (
            answer_key(r) == winner,
            "cropped_stem" not in flags,
            "cropped_options" not in flags,
            len(r["stem"]),
        )

    return max(members, key=quality)


def resolve_answer(options: list[str], winner: frozenset[str]) -> list[int] | None:
    normed = [norm(o) for o in options]
    idx = []
    for ans in winner:
        best = max(range(len(normed)), key=lambda i: ratio(ans, normed[i]))
        if ratio(ans, normed[best]) < OPT_RATIO:
            return None
        idx.append(best)
    return sorted(set(idx)) if len(set(idx)) == len(winner) else None


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    records = load_records(Path(sys.argv[1]))
    groups = group_records(records)

    bank, conflicts, unresolved = [], [], []
    for members in groups:
        votes = Counter(k for k in (answer_key(r) for r in members) if k is not None)
        files = [r["file"] for r in members]
        if not votes:
            unresolved.append((members[0], files, "no screenshot shows the answer"))
            continue
        ranked = votes.most_common()
        winner = ranked[0][0]
        if len(ranked) > 1:
            conflicts.append((members[0], files, ranked))
        rep = pick_representative(members, winner)
        answer = resolve_answer(rep["options"], winner)
        if answer is None:
            unresolved.append((rep, files, "answer text does not match the options"))
            continue
        if rep["type"] == "single" and len(answer) != 1:
            unresolved.append((rep, files, f"single-answer question with {len(answer)} answers"))
            continue
        flags = set().union(*(set(r.get("flags", [])) for r in members))
        seen_points = Counter(r["points"] for r in members if isinstance(r.get("points"), int))
        bank.append({
            "points": seen_points.most_common(1)[0][0] if seen_points else DEFAULT_POINTS[rep["type"]],
            "type": rep["type"],
            "question": rep["stem"].strip(),
            "options": [o.strip() for o in rep["options"]],
            "answer": answer,
            "shuffle": rep["type"] != "tf" and "option_refs_other_options" not in flags,
            "note": (rep.get("figure_note") or "").strip(),
            "seen": len(members),
            "sources": sorted(set(files)),
            "contested": len(ranked) > 1,
        })

    order = {"single": 0, "multi": 1, "tf": 2}
    bank.sort(key=lambda q: (order[q["type"]], q["question"].lower()))
    for i, q in enumerate(bank, 1):
        q["id"] = f"Q{i:03d}"

    public = [{k: q[k] for k in ("id", "type", "points", "question", "options", "answer", "shuffle", "note")}
              for q in bank]
    counts = Counter(q["type"] for q in bank)
    (ROOT / "questions.json").write_text(
        json.dumps({"exam": "HCCDA-AI", "count": len(public), "by_type": dict(counts), "questions": public},
                   ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    write_markdown(bank, counts)
    write_report(records, groups, bank, conflicts, unresolved)
    print(f"records={len(records)} groups={len(groups)} unique={len(bank)} by_type={dict(counts)} "
          f"conflicts={len(conflicts)} unresolved={len(unresolved)}")
    return 0


def write_markdown(bank: list[dict], counts: Counter) -> None:
    title = {"single": "Single-Answer Questions", "multi": "Multiple-Answer Questions", "tf": "True or False"}
    lines = ["# HCCDA-AI Unique Question Bank", "",
             f"{len(bank)} unique questions: {counts['single']} single-answer, {counts['multi']} multiple-answer, "
             f"{counts['tf']} true/false. Answers are taken from the official answer shown on the exam review screens.",
             ""]
    current = None
    for q in bank:
        if q["type"] != current:
            current = q["type"]
            lines += [f"## {title[current]}", ""]
        lines.append(f"**{q['id']}.** {q['question']}")
        lines.append("")
        if q["type"] == "tf":
            lines.append(f"**Answer:** {q['options'][q['answer'][0]]}")
        else:
            for i, opt in enumerate(q["options"]):
                mark = " ✅" if i in q["answer"] else ""
                lines.append(f"- {'ABCDEFGH'[i]}. {opt}{mark}")
            lines.append("")
            lines.append(f"**Answer:** {''.join('ABCDEFGH'[i] for i in q['answer'])}")
        lines.append("")
    (ROOT / "QUESTIONS.md").write_text("\n".join(lines), encoding="utf-8")


def write_report(records, groups, bank, conflicts, unresolved) -> None:
    lines = ["# Build report", "",
             f"- Screenshots transcribed: {len(records)}",
             f"- Question groups (after de-duplication): {len(groups)}",
             f"- Unique questions in bank: {len(bank)}",
             f"- Answer conflicts (resolved by majority vote): {len(conflicts)}",
             f"- Unresolved (excluded from bank): {len(unresolved)}",
             f"- Non-question / unknown screenshots: "
             f"{sum(1 for r in records if r.get('type') not in ('single', 'multi', 'tf'))}", ""]
    lines += ["## Answer conflicts", ""]
    for rec, files, ranked in conflicts:
        votes = "; ".join(f"{sorted(k)} x{n}" for k, n in ranked)
        lines.append(f"- {rec['stem'][:120]}\n  - votes: {votes}\n  - files: {', '.join(files)}")
    lines += ["", "## Unresolved", ""]
    for rec, files, why in unresolved:
        lines.append(f"- ({why}) {rec['stem'][:120]}\n  - files: {', '.join(files)}")
    lines += ["", "## Unknown screenshots", ""]
    lines += [f"- {r['file']}: {r.get('flags')}" for r in records if r.get("type") not in ("single", "multi", "tf")]
    lines += ["", "## Questions seen in only one screenshot (verify these first)", ""]
    lines += [f"- {q['id']} ({q['sources'][0]}): {q['question'][:100]}" for q in bank if q["seen"] == 1]
    (ROOT / "tools" / "build_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
