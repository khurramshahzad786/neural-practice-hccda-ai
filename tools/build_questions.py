"""Merge per-source transcriptions into one de-duplicated, source-labelled question bank.

Usage:
    python tools/build_questions.py [transcriptions_dir]     (default: tools/transcriptions)

Layout: one sub-folder per source key from tools/sources.json, each holding JSON arrays of
records (one record per screenshot / parsed question).

Writes (project root):
    questions.json         - the bank the Streamlit app loads (with a sources list)
    QUESTIONS.md           - human-readable list grouped by source
    tools/build_report.md  - duplicates, answer conflicts, unresolved items

Duplicate detection (across all sources): same type + (exact or fuzzy stem) + matching option set,
option order ignored. A question found in several sources belongs to the most trusted source
(lowest "trust" number) and lists the others in "also_in". Its answer comes only from that source
(majority vote over its screenshots); disagreeing answers from other sources are reported.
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
TYPE_ORDER = {"single": 0, "multi": 1, "tf": 2}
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


def load_sources() -> dict[str, dict]:
    data = json.loads((ROOT / "tools" / "sources.json").read_text(encoding="utf-8"))
    return {s["key"]: s for s in data["sources"]}


def load_records(src: Path, sources: dict[str, dict]) -> list[dict]:
    records = []
    for key in sorted(sources, key=lambda k: sources[k]["trust"]):
        for path in sorted((src / key).glob("*.json")):
            for rec in json.loads(path.read_text(encoding="utf-8")):
                rec["_source"] = key
                records.append(rec)
    return records


def tf_normalize(rec: dict) -> None:
    rec["options"] = ["True", "False"]
    ans = (rec.get("answer_letters") or "").strip().lower()
    rec["answer_texts"] = ["True"] if ans in ("true", "a", "t") else ["False"] if ans in ("false", "b", "f") else []


def answer_key(rec: dict) -> frozenset[str] | None:
    texts = rec.get("answer_texts") or []
    if not rec.get("answer_letters") or not texts:
        return None
    return frozenset(norm(t) for t in texts)


def same_answer(a: frozenset[str], b: frozenset[str]) -> bool:
    """Equal answer sets, tolerating small wording differences between sources."""
    return a == b or options_match(sorted(a), sorted(b))


def group_records(records: list[dict]) -> list[list[dict]]:
    groups: list[dict] = []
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
            if g["type"] == rec["type"] and stems_match(stem, g["stem"], cropped or g["cropped"]) and (
                rec["type"] == "tf" or options_match(opts, g["opts"])
            ):
                target = g
                break
        if target is None:
            groups.append({"type": rec["type"], "stem": stem, "opts": opts, "cropped": cropped, "members": [rec]})
        else:
            target["members"].append(rec)
            if len(stem) > len(target["stem"]) and not cropped:
                target["stem"], target["opts"], target["cropped"] = stem, opts, False
    return [g["members"] for g in groups]


def pick_representative(members: list[dict], winner: frozenset[str]) -> dict:
    def quality(r: dict) -> tuple:
        flags = set(r.get("flags", []))
        return (answer_key(r) == winner, "cropped_stem" not in flags, "cropped_options" not in flags, len(r["stem"]))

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


def build(records: list[dict], sources: dict[str, dict]):
    bank, conflicts, cross, unresolved = [], [], [], []
    groups = group_records(records)
    for members in groups:
        answered = [r for r in members if answer_key(r) is not None]
        files = [r["file"] for r in members]
        if not answered:
            unresolved.append((members[0], files, "no source shows the answer"))
            continue
        primary = min(answered, key=lambda r: sources[r["_source"]]["trust"])["_source"]
        prim = [r for r in members if r["_source"] == primary]
        votes = Counter(k for k in (answer_key(r) for r in prim) if k is not None).most_common()
        winner = votes[0][0]
        if len(votes) > 1:
            conflicts.append((prim[0], [r["file"] for r in prim], votes))
        for r in answered:
            if r["_source"] != primary and not same_answer(answer_key(r), winner):
                cross.append((r, primary, winner))
        rep = pick_representative(prim, winner)
        answer = resolve_answer(rep["options"], winner)
        if answer is None or (rep["type"] == "single" and len(answer) != 1):
            unresolved.append((rep, files, "answer does not map to exactly the right options"))
            continue
        flags = set().union(*(set(r.get("flags", [])) for r in prim))
        pts = Counter(r["points"] for r in prim if isinstance(r.get("points"), int))
        explanation = next((r.get("explanation", "").strip() for r in prim if r.get("explanation")), "")
        bank.append({
            "source": primary,
            "also_in": sorted({r["_source"] for r in members} - {primary}, key=lambda k: sources[k]["trust"]),
            "type": rep["type"],
            "points": pts.most_common(1)[0][0] if pts else DEFAULT_POINTS[rep["type"]],
            "question": rep["stem"].strip(),
            "options": [o.strip() for o in rep["options"]],
            "answer": answer,
            "shuffle": rep["type"] != "tf" and "option_refs_other_options" not in flags,
            "explanation": explanation,
            "ref": (rep.get("ref") or "").strip(),
            "note": (rep.get("figure_note") or "").strip(),
            "outside_outline": "outside_outline" in flags,
            "disputed": "disputed" in flags,
            "seen": len(members),
            "sources_files": sorted(set(files)),
        })
    return groups, bank, conflicts, cross, unresolved


def main() -> int:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "tools" / "transcriptions"
    sources = load_sources()
    records = load_records(src, sources)
    groups, bank, conflicts, cross, unresolved = build(records, sources)

    bank.sort(key=lambda q: (sources[q["source"]]["trust"], TYPE_ORDER[q["type"]], q["question"].lower()))
    prefix = {key: key[0].upper() for key in sources}
    counters: Counter = Counter()
    for q in bank:
        counters[q["source"]] += 1
        q["id"] = f"{prefix[q['source']]}{counters[q['source']]:03d}"

    fields = ("id", "source", "also_in", "type", "points", "question", "options", "answer", "shuffle",
              "explanation", "ref", "note", "outside_outline", "disputed")
    public = [{k: q[k] for k in fields} for q in bank]
    source_list = [
        {k: s[k] for k in ("key", "name", "description", "answers")}
        | {"count": counters[s["key"]], "also_count": sum(s["key"] in q["also_in"] for q in bank)}
        for s in sorted(sources.values(), key=lambda s: s["trust"])
    ]
    (ROOT / "questions.json").write_text(
        json.dumps({"exam": "HCCDA-AI", "count": len(public), "sources": source_list, "questions": public},
                   ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    write_markdown(bank, sources, source_list)
    write_report(records, groups, bank, conflicts, cross, unresolved, sources)
    print(f"records={len(records)} groups={len(groups)} unique={len(bank)} "
          f"by_source={dict(counters)} by_type={dict(Counter(q['type'] for q in bank))} "
          f"conflicts={len(conflicts)} cross_source_conflicts={len(cross)} unresolved={len(unresolved)}")
    return 0


def write_markdown(bank: list[dict], sources: dict, source_list: list[dict]) -> None:
    title = {"single": "Single answer", "multi": "Multiple answer", "tf": "True or False"}
    lines = ["# HCCDA-AI Practice Portal: Question Bank", "",
             f"{len(bank)} unique questions from {sum(1 for s in source_list if s['count'])} sources. "
             "Each section names where its questions come from and how the answers were obtained.", ""]
    for s in source_list:
        qs = [q for q in bank if q["source"] == s["key"]]
        if not qs:
            continue
        lines += [f"## {s['name']} ({len(qs)} questions)", "", f"*{s['description']}*  ",
                  f"**Answers:** {s['answers']}", ""]
        current = None
        for q in qs:
            if q["type"] != current:
                current = q["type"]
                lines += [f"### {title[current]}", ""]
            badges = []
            if q["also_in"]:
                badges.append("also in: " + ", ".join(sources[k]["name"] for k in q["also_in"]))
            if q["outside_outline"]:
                badges.append("outside exam outline")
            if q["disputed"]:
                badges.append("answer keys disagree")
            lines.append(f"**{q['id']}.** {q['question']}" + (f"  _({'; '.join(badges)})_" if badges else ""))
            lines.append("")
            if q["type"] == "tf":
                lines.append(f"**Answer:** {q['options'][q['answer'][0]]}")
            else:
                for i, opt in enumerate(q["options"]):
                    lines.append(f"- {'ABCDEFGH'[i]}. {opt}{' ✅' if i in q['answer'] else ''}")
                lines += ["", f"**Answer:** {''.join('ABCDEFGH'[i] for i in q['answer'])}"]
            if q["explanation"]:
                lines += ["", f"> {q['explanation']}"]
            lines.append("")
    (ROOT / "QUESTIONS.md").write_text("\n".join(lines), encoding="utf-8")


def write_report(records, groups, bank, conflicts, cross, unresolved, sources) -> None:
    per_source = Counter(r["_source"] for r in records)
    lines = ["# Build report", "",
             "- Records per source: " + ", ".join(f"{sources[k]['name']} {n}" for k, n in per_source.items()),
             f"- Question groups after de-duplication: {len(groups)}",
             f"- Unique questions in bank: {len(bank)}",
             f"- Answer conflicts inside a source (majority vote used): {len(conflicts)}",
             f"- Cross-source disagreements (most trusted source used): {len(cross)}",
             f"- Unresolved (excluded): {len(unresolved)}",
             f"- Non-question screenshots: {sum(1 for r in records if r.get('type') not in ('single', 'multi', 'tf'))}",
             "", "## Cross-source disagreements", ""]
    for r, primary, winner in cross:
        lines.append(f"- {r['stem'][:110]}\n  - {sources[primary]['name']} (used): {sorted(winner)}\n"
                     f"  - {sources[r['_source']]['name']} ({r['file']}): {r['answer_texts']}")
    lines += ["", "## Answer conflicts inside a source", ""]
    for rec, files, votes in conflicts:
        lines.append(f"- {rec['stem'][:110]}\n  - votes: " + "; ".join(f"{sorted(k)} x{n}" for k, n in votes))
    lines += ["", "## Unresolved", ""]
    lines += [f"- ({why}) {rec['stem'][:110]} [{', '.join(files[:5])}]" for rec, files, why in unresolved]
    lines += ["", "## Disputed answers (no official key; keys disagreed)", ""]
    lines += [f"- {q['id']}: {q['question'][:100]}" for q in bank if q["disputed"]]
    lines += ["", "## Non-question screenshots", ""]
    lines += [f"- {r['file']}" for r in records if r.get("type") not in ("single", "multi", "tf")]
    (ROOT / "tools" / "build_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
