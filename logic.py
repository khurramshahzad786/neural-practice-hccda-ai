"""Exam state and scoring for the HCCDA-AI Practice Portal.

All per-student state lives in st.session_state, so every browser session is
independent. Questions and their options are reshuffled on every start/restart;
grading uses ORIGINAL option indices, so shuffling never changes the right answer.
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


@st.cache_data(show_spinner=False)
def _load_data(file_version: tuple[int, int]) -> tuple[dict[str, dict], list[dict]]:
    """Read-only question bank + source list, shared safely across sessions (never mutated).
    file_version is part of the cache key, so an updated questions.json is picked up after a redeploy."""
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    return {q["id"]: q for q in data["questions"]}, data["sources"]


def load_data() -> tuple[dict[str, dict], list[dict]]:
    stat = DATA_FILE.stat()
    return _load_data((stat.st_mtime_ns, stat.st_size))


BANK, SOURCES = load_data()
SOURCE_BY_KEY = {s["key"]: s for s in SOURCES}


def ss():
    return st.session_state


def q_points(q: dict) -> int:
    return int(q.get("points") or POINTS[q["type"]])


def in_sources(q: dict, sources: list[str]) -> bool:
    """A question belongs to its own source and to every source listed in also_in."""
    return q["source"] in sources or any(k in sources for k in q.get("also_in", []))


def select_ids(sources: list[str] | None = None, types: list[str] | None = None) -> list[str]:
    """Every question matching the filters (None = no filter)."""
    return [qid for qid, q in BANK.items()
            if (sources is None or in_sources(q, sources)) and (types is None or q["type"] in types)]


def build_exam(ids: list[str]) -> list[dict]:
    """Order like the real exam (single, then multi, then true/false), shuffling questions
    within each group and, where allowed, the options of each question."""
    rng = random.SystemRandom()
    chosen = []
    for qtype in TYPES:
        group = [qid for qid in ids if BANK[qid]["type"] == qtype]
        rng.shuffle(group)
        chosen += group
    exam = []
    for qid in chosen:
        q = BANK[qid]
        order = list(range(len(q["options"])))
        if q.get("shuffle", True) and q["type"] != "tf":
            rng.shuffle(order)
        exam.append({"qid": qid, "order": order})
    return exam


def start_exam(title: str, sources: list[str] | None = None, types: list[str] | None = None) -> None:
    ids = select_ids(sources, types)
    if not ids:
        st.toast("No questions match that selection.")
        return
    s = ss()
    s.exam = build_exam(ids)
    s.exam_title = title
    s.filters = (sources, types)
    s.idx = 0
    s.answers = {}  # pos -> sorted ORIGINAL option indices (locked once answered)
    s.pending = {}  # pos -> set of ORIGINAL option indices (multi, before submit)
    s.started = time.time()
    s.finished_at = None
    s.run = s.get("run", 0) + 1  # new widget keys => fresh widgets on restart
    s.stage = "exam"


def restart() -> None:
    sources, types = ss().filters
    start_exam(ss().exam_title, sources, types)


def go_home() -> None:
    ss().stage = "home"


def is_correct(pos: int) -> bool:
    picked = ss().answers.get(pos)
    return picked is not None and sorted(picked) == sorted(BANK[ss().exam[pos]["qid"]]["answer"])


def answer_single(pos: int, orig: int) -> None:
    if pos not in ss().answers:
        ss().answers[pos] = [orig]


def toggle_multi(pos: int, orig: int) -> None:
    if pos not in ss().answers:
        ss().pending.setdefault(pos, set()).symmetric_difference_update({orig})


def submit_multi(pos: int) -> None:
    sel = ss().pending.get(pos)
    if sel and pos not in ss().answers:
        ss().answers[pos] = sorted(sel)


def goto(pos: int) -> None:
    ss().idx = max(0, min(pos, len(ss().exam) - 1))


def on_jump() -> None:
    key = f"jump_{ss().run}"
    val = ss().get(key)
    if val is not None:
        goto(int(val) - 1)
    ss()[key] = None


def finish() -> None:
    ss().finished_at = time.time()
    ss().stage = "result"


def score() -> tuple[int, int, int]:
    got = total = correct = 0
    for pos, item in enumerate(ss().exam):
        pts = q_points(BANK[item["qid"]])
        total += pts
        if is_correct(pos):
            got += pts
            correct += 1
    return got, total, correct


def fmt_duration(seconds: float) -> str:
    h, rem = divmod(int(seconds), 3600)
    m, s = divmod(rem, 60)
    return f"{h}h {m:02d}m {s:02d}s" if h else f"{m}m {s:02d}s"
