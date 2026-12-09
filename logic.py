"""Exam state, scoring and per-student study data for the HCCDA-AI Practice Portal.

Everything a student does lives in st.session_state (server memory, one browser session). Nothing is written
to disk: when the session ends (tab closed or page refreshed), progress, bookmarks, notes and the AI key are gone.

Questions and their options are reshuffled on every start; grading uses ORIGINAL option indices, so shuffling
never changes the right answer.
"""

from __future__ import annotations

import json
import random
import time
from pathlib import Path

import streamlit as st

DATA_FILE = Path(__file__).parent / "questions.json"
POINTS = {"single": 3, "multi": 4, "tf": 3}
TYPES = list(POINTS)
REAL_EXAM_MIX = {"single": 12, "multi": 9, "tf": 9}  # 30 questions, as in the real HCCDA-AI exam
DEFAULT_SETTINGS = {
    "default_source": "huawei",
    "mode": "practice",        # "practice" = instant feedback, "mock" = timed, results at the end
    "per_session": 0,          # 0 = all questions of the chosen source
    "mock_minutes": 60,        # editable in Settings
    "show_explanations": True,
}


@st.cache_data(show_spinner=False)
def _load_data(file_version: tuple[int, int]) -> tuple[dict[str, dict], list[dict]]:
    """Read-only question bank + source list, shared safely across sessions (never mutated).
    file_version is part of the cache key, so an updated questions.json is picked up after a redeploy."""
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    return {q["id"]: q for q in data["questions"]}, data["sources"]


def data_stamp() -> tuple[int, int]:
    """Version of questions.json on disk (reload_guard re-imports this module when it changes)."""
    stat = DATA_FILE.stat()
    return stat.st_mtime_ns, stat.st_size


def load_data() -> tuple[dict[str, dict], list[dict]]:
    return _load_data(data_stamp())


DATA_STAMP = data_stamp()
BANK, SOURCES = load_data()
SOURCE_BY_KEY = {s["key"]: s for s in SOURCES}
OFFICIAL_SOURCES = {"huawei", "teacher"}  # teacher questions use the official Huawei answers


def ss():
    return st.session_state


def init_state() -> None:
    """Per-session defaults (idempotent)."""
    s = ss()
    s.setdefault("settings", dict(DEFAULT_SETTINGS))
    s.setdefault("history", [])       # finished sessions, newest last
    s.setdefault("bookmarks", set())  # question ids
    s.setdefault("mistakes", {})      # question id -> times answered wrong
    s.setdefault("stage", "idle")     # idle | exam | result


def q_points(q: dict) -> int:
    return int(q.get("points") or POINTS[q["type"]])


def in_sources(q: dict, sources: list[str]) -> bool:
    """A question belongs to its own source and to every source listed in also_in."""
    return q["source"] in sources or any(k in sources for k in q.get("also_in", []))


def select_ids(sources: list[str] | None = None, types: list[str] | None = None) -> list[str]:
    """Every question matching the filters (None = no filter)."""
    return [qid for qid, q in BANK.items()
            if (sources is None or in_sources(q, sources)) and (types is None or q["type"] in types)]


def section_keys() -> list[str]:
    return [s["key"] for s in SOURCES if select_ids([s["key"]])]


def build_exam(ids: list[str], limit: int = 0, real_mix: bool = False) -> list[dict]:
    """Order like the real exam (single, then multi, then true/false), shuffling questions within each
    group and, where allowed, the options of each question. limit > 0 samples that many questions;
    real_mix samples the real exam's 12 / 9 / 9 split."""
    rng = random.SystemRandom()
    groups = {t: [qid for qid in ids if BANK[qid]["type"] == t] for t in TYPES}
    for group in groups.values():
        rng.shuffle(group)
    if real_mix:
        groups = {t: groups[t][:n] for t, n in REAL_EXAM_MIX.items()}
    elif limit and limit < len(ids):
        # keep each type's share roughly proportional, then trim to the exact limit
        quota = {t: round(limit * len(g) / len(ids)) for t, g in groups.items()}
        picked = {t: g[:quota[t]] for t, g in groups.items()}
        spare = [qid for t in TYPES for qid in groups[t][quota[t]:]]
        while sum(map(len, picked.values())) < limit and spare:
            qid = spare.pop(0)
            picked[BANK[qid]["type"]].append(qid)
        groups = picked
        while sum(map(len, groups.values())) > limit:
            biggest = max(TYPES, key=lambda t: len(groups[t]))
            groups[biggest].pop()
    exam = []
    for t in TYPES:
        for qid in groups[t]:
            q = BANK[qid]
            order = list(range(len(q["options"])))
            if q.get("shuffle", True) and q["type"] != "tf":
                rng.shuffle(order)
            exam.append({"qid": qid, "order": order})
    return exam


def start_exam(title: str, sources: list[str] | None = None, types: list[str] | None = None,
               mode: str = "practice", limit: int = 0, real_mix: bool = False,
               ids: list[str] | None = None) -> bool:
    """Start a new attempt. Returns False when nothing matches."""
    init_state()
    pool = ids if ids is not None else select_ids(sources, types)
    if not pool:
        st.toast("No questions match that selection.")
        return False
    s = ss()
    s.exam = build_exam(pool, limit=limit, real_mix=real_mix)
    s.exam_title = title
    s.exam_mode = mode
    s.exam_args = dict(title=title, sources=sources, types=types, mode=mode, limit=limit, real_mix=real_mix,
                       ids=ids)
    s.idx = 0
    s.answers = {}   # pos -> sorted ORIGINAL option indices
    s.pending = {}   # pos -> set of ORIGINAL option indices (multi-answer, before submit)
    s.flags = set()  # positions flagged for review
    s.started = time.time()
    s.deadline = s.started + 60 * int(s.settings["mock_minutes"]) if mode == "mock" else None
    s.finished_at = None
    s.recorded = False
    s.celebrated = False
    s.review_pos = None
    if mode == "mock":  # the AI tutor must not carry earlier question/answer context into a mock exam
        s.tutor_msgs = []
        for key in ("tutor_ask", "tutor_pending", "tutor_prefill"):
            s.pop(key, None)
    s.run = s.get("run", 0) + 1  # new widget keys => fresh widgets on restart
    s.stage = "exam"
    s.goto = "exam"
    return True


def restart() -> None:
    start_exam(**ss().exam_args)


def is_mock() -> bool:
    return ss().get("exam_mode") == "mock"


def locked(pos: int) -> bool:
    """Practice answers lock once given; mock answers stay editable until the exam ends."""
    return pos in ss().answers and (not is_mock() or ss().stage == "result")


def reveal(pos: int) -> bool:
    """Show right/wrong for this question now?"""
    return ss().stage == "result" or (not is_mock() and pos in ss().answers)


def is_correct(pos: int) -> bool:
    picked = ss().answers.get(pos)
    return picked is not None and sorted(picked) == sorted(BANK[ss().exam[pos]["qid"]]["answer"])


def answer_single(pos: int, orig: int) -> None:
    if not locked(pos):
        ss().answers[pos] = [orig]


def toggle_multi(pos: int, orig: int) -> None:
    if not locked(pos):
        ss().pending.setdefault(pos, set(ss().answers.get(pos, []))).symmetric_difference_update({orig})


def submit_multi(pos: int) -> None:
    sel = ss().pending.get(pos)
    if sel and not locked(pos):
        ss().answers[pos] = sorted(sel)


def toggle_flag(pos: int) -> None:
    ss().flags.symmetric_difference_update({pos})


def toggle_bookmark(qid: str) -> None:
    init_state()
    ss().bookmarks.symmetric_difference_update({qid})


def goto(pos: int) -> None:
    ss().idx = max(0, min(pos, len(ss().exam) - 1))


def time_left() -> float | None:
    deadline = ss().get("deadline")
    return None if deadline is None else max(0.0, deadline - time.time())


def finish() -> None:
    """End the attempt (idempotent): record it in history and the mistake notebook."""
    s = ss()
    if s.get("stage") != "exam":
        return
    s.finished_at = time.time()
    s.stage = "result"
    s.goto = "results"
    if s.get("recorded"):
        return
    s.recorded = True
    got, total, correct = score()
    by_source: dict[str, list[int]] = {}
    by_type: dict[str, list[int]] = {}
    for pos, item in enumerate(s.exam):
        q = BANK[item["qid"]]
        ok = is_correct(pos)
        for bucket, key in ((by_source, q["source"]), (by_type, q["type"])):
            bucket.setdefault(key, [0, 0])
            bucket[key][0] += ok
            bucket[key][1] += 1
        if pos in s.answers and not ok:
            s.mistakes[item["qid"]] = s.mistakes.get(item["qid"], 0) + 1
        elif ok:
            s.mistakes.pop(item["qid"], None)  # answered correctly: no longer a mistake
    s.history.append({
        "title": s.exam_title, "mode": s.exam_mode, "when": s.finished_at,
        "pct": round(100 * got / total) if total else 0, "got": got, "total": total,
        "correct": correct, "questions": len(s.exam), "answered": len(s.answers),
        "seconds": round(s.finished_at - s.started), "by_source": by_source, "by_type": by_type,
    })


def score() -> tuple[int, int, int]:
    got = total = correct = 0
    for pos, item in enumerate(ss().exam):
        pts = q_points(BANK[item["qid"]])
        total += pts
        if is_correct(pos):
            got += pts
            correct += 1
    return got, total, correct


def clear_study_data() -> None:
    """Forget progress, bookmarks and mistakes for this session (the AI key is handled separately)."""
    s = ss()
    for key in ("history", "bookmarks", "mistakes", "exam", "answers", "pending", "flags"):
        s.pop(key, None)
    s.stage = "idle"
    init_state()


def fmt_duration(seconds: float) -> str:
    h, rem = divmod(int(seconds), 3600)
    m, sec = divmod(rem, 60)
    return f"{h}h {m:02d}m {sec:02d}s" if h else f"{m}m {sec:02d}s"


def fmt_clock(seconds: float) -> str:
    h, rem = divmod(int(seconds), 3600)
    m, sec = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{sec:02d}"
