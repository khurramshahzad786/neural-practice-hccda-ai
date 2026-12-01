"""Resolve answers for the Scribd set (it has no official key) by a 3-way vote.

Inputs (tools/scribd_answers/):
    scribd_questions.json  - parsed questions (tools/parse_scribd.py)
    answers_user_key.json  - answer key supplied by the user (with explanations)
    answers_neural.json    - independent answers by Neural ThinkPad
    answers_verifier.json  - blind answers by a separate verifier, checked against Huawei Cloud docs
Output:
    tools/transcriptions/scribd/scribd.json - transcription records for the build script

Majority wins. Questions where the three keys are not unanimous get flag "disputed" and the
explanation tells students which keys disagreed. Questions on topics outside the official
HCCDA-AI exam outline (cloud ops, MLOps, security, Python libraries) get "outside_outline".
"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "scribd_answers"
OUT = ROOT / "transcriptions" / "scribd" / "scribd.json"

OFF_OUTLINE = re.compile(
    r"cloud eye|hilens|containeri[sz]|mlops|ci/cd|continuous integration|\bvpc\b|\biam\b|\bswr\b|functiongraph|"
    r"api gateway|pandas|requests library|devcloud|security group|serverless|least privilege|multi-factor|"
    r"well-architected|architecture|private network|security best|securing your|ecs instances|container images",
    re.I,
)


def as_text(q: dict, answer: str) -> str:
    """Render an answer as option text ("True"/"False" stay as is)."""
    if q["type"] == "tf":
        return answer
    return " + ".join(f'"{q["options"][ord(c) - 65]}"' for c in answer)


def strip_letter_refs(text: str) -> str:
    """Drop parenthesised option letters such as 'C (full-scale training)' -> 'full-scale training'."""
    return re.sub(r"\b[A-D] \(([^)]*)\)", r"\1", text)


def load(name: str) -> dict:
    return json.loads((SRC / name).read_text(encoding="utf-8"))


def main() -> None:
    questions = load("scribd_questions.json")
    user, mine, ver = load("answers_user_key.json"), load("answers_neural.json"), load("answers_verifier.json")
    records, disputed = [], []
    for q in questions:
        _, set_key, qkey = q["file"].split("-")
        votes = {
            "shared Scribd answer key": user[set_key][qkey]["answer"],
            "Neural ThinkPad": mine[set_key][qkey],
            "doc-checked reviewer": ver[set_key][qkey]["answer"],
        }
        ranked = Counter(votes.values()).most_common()
        answer, n = ranked[0]
        if n == 1:  # all three differ: trust the doc-checked reviewer
            answer = votes["doc-checked reviewer"]
        flags = []
        user_expl = user[set_key][qkey].get("explanation", "")
        explanation = (user_expl if votes["shared Scribd answer key"] == answer and user_expl
                       else ver[set_key][qkey].get("why", ""))
        explanation = strip_letter_refs(explanation)
        if n < 3:
            flags.append("disputed")
            # Options are shuffled in the app, so name other views by option TEXT, never by letter.
            others = "; ".join(f"{who}: {as_text(q, a)}" for who, a in votes.items() if a != answer)
            explanation = (explanation + " " if explanation else "") + f"(Answer keys disagree. Other view, {others}.)"
            disputed.append((q["file"], votes, answer))
        text = q["stem"] + " " + " ".join(q["options"])
        if OFF_OUTLINE.search(text):
            flags.append("outside_outline")
        if q["type"] == "tf":
            texts = [answer]
        else:
            texts = [q["options"][ord(c) - 65] for c in answer]
        records.append({**q, "answer_letters": answer, "answer_texts": texts,
                        "explanation": explanation.strip(), "ref": f"Scribd set {set_key[-1]}, {qkey}",
                        "flags": flags})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(records, ensure_ascii=False, indent=1), encoding="utf-8")
    off = sum("outside_outline" in r["flags"] for r in records)
    print(f"records={len(records)} unanimous={len(records) - len(disputed)} disputed={len(disputed)} "
          f"outside_outline={off}")
    for f, votes, a in disputed:
        print(f"  {f}: chosen={a} votes={votes}")


if __name__ == "__main__":
    main()
