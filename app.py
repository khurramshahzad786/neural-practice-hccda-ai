"""Neural Practice: HCCDA-AI exam practice app by Neural ThinkPad.

Every browser session keeps its own exam in st.session_state, so students
never share progress. Question order and option order are reshuffled on
every start/restart; grading uses original option indices, so shuffling
can never change which answer is correct.
"""

from __future__ import annotations

import html
import json
import random
import time
from pathlib import Path

import streamlit as st

APP_NAME = "Neural Practice"
COMPANY = "Neural ThinkPad"
EXAM_NAME = "HCCDA-AI"
DATA_FILE = Path(__file__).parent / "questions.json"
LETTERS = "ABCDEFGHIJ"
POINTS = {"single": 3, "multi": 4, "tf": 3}
TYPE_LABEL = {"single": "Single Answer", "multi": "Multiple Answer", "tf": "True / False"}
PASS_PERCENT = 60

st.set_page_config(
    page_title=f"{APP_NAME} · {EXAM_NAME}",
    page_icon="🧠",
    layout="centered",
    initial_sidebar_state="collapsed",
)


# --------------------------------------------------------------------------- data
@st.cache_data(show_spinner=False)
def load_bank() -> dict[str, dict]:
    """Read-only question bank, shared safely across sessions (never mutated)."""
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    return {q["id"]: q for q in data["questions"]}


BANK = load_bank()


# --------------------------------------------------------------------------- styling
CSS_FILE = Path(__file__).parent / "assets" / "style.css"
st.markdown(f"<style>{CSS_FILE.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


# --------------------------------------------------------------------------- helpers
def q_points(q: dict) -> int:
    return int(q.get("points") or POINTS[q["type"]])


def esc(text: str) -> str:
    return html.escape(text, quote=False)


def md_label(text: str) -> str:
    """Escape markdown control characters for button labels."""
    for ch in "\\`*_[]<>#|~$":
        text = text.replace(ch, "\\" + ch)
    return text


def ss():
    return st.session_state


def build_exam(mode: str, type_filter: list[str] | None = None) -> list[dict]:
    """Pick questions for this run and shuffle question order and option order."""
    rng = random.SystemRandom()
    ids_by_type: dict[str, list[str]] = {"single": [], "multi": [], "tf": []}
    for qid, q in BANK.items():
        ids_by_type[q["type"]].append(qid)

    # "full": every question in the bank, so students practise all of them each attempt.
    # "type": only the selected question types.
    types = list(ids_by_type) if mode == "full" else (type_filter or list(ids_by_type))
    chosen = [qid for t in types for qid in ids_by_type[t]]

    rng.shuffle(chosen)
    exam = []
    for qid in chosen:
        q = BANK[qid]
        order = list(range(len(q["options"])))
        if q.get("shuffle", True) and q["type"] != "tf":
            rng.shuffle(order)
        exam.append({"qid": qid, "order": order})
    return exam


def start_exam(mode: str, type_filter: list[str] | None = None) -> None:
    exam = build_exam(mode, type_filter)
    if not exam:
        st.toast("No questions match that selection.")
        return
    s = ss()
    s.exam = exam
    s.mode = mode
    s.type_filter = type_filter
    s.idx = 0
    s.answers = {}  # pos -> sorted list of ORIGINAL option indices (locked)
    s.pending = {}  # pos -> set of ORIGINAL option indices (multi, before submit)
    s.started = time.time()
    s.finished_at = None
    s.run = s.get("run", 0) + 1  # new widget keys => fresh widgets on restart
    s.stage = "exam"


def restart() -> None:
    start_exam(ss().mode, ss().get("type_filter"))


def go_home() -> None:
    ss().stage = "home"


def is_correct(pos: int) -> bool:
    item = ss().exam[pos]
    picked = ss().answers.get(pos)
    return picked is not None and sorted(picked) == sorted(BANK[item["qid"]]["answer"])


def answer_single(pos: int, orig: int) -> None:
    if pos not in ss().answers:
        ss().answers[pos] = [orig]


def toggle_multi(pos: int, orig: int) -> None:
    if pos in ss().answers:
        return
    sel = ss().pending.setdefault(pos, set())
    sel.symmetric_difference_update({orig})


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
    seconds = int(seconds)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h}h {m:02d}m {s:02d}s" if h else f"{m}m {s:02d}s"


def letters_for(orig_indices: list[int], order: list[int]) -> str:
    return ", ".join(LETTERS[order.index(i)] for i in sorted(orig_indices, key=order.index))


# --------------------------------------------------------------------------- views
def view_home() -> None:
    counts = {t: sum(1 for q in BANK.values() if q["type"] == t) for t in POINTS}
    st.markdown(
        f"""
        <div class="np-hero">
          <div class="brand">{COMPANY}</div>
          <h1>{APP_NAME}</h1>
          <p>Free practice for the Huawei <b>{EXAM_NAME}</b> certification. Instant feedback,
          fresh shuffle on every attempt, and a final score at the end.</p>
        </div>
        <div class="np-stats">
          <div class="np-stat"><b>{len(BANK)}</b><span>Unique questions</span></div>
          <div class="np-stat"><b>{counts['single']}</b><span>Single answer</span></div>
          <div class="np-stat"><b>{counts['multi']}</b><span>Multiple answer</span></div>
          <div class="np-stat"><b>{counts['tf']}</b><span>True / False</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("#### Choose a practice mode")
    tab_full, tab_type = st.tabs(["🎯 Full practice exam", "🧩 Practice by type"])
    with tab_full:
        st.markdown(
            f"**All {len(BANK)} questions** ({counts['single']} single answer, {counts['multi']} multiple "
            f"answer, {counts['tf']} true/false). Every attempt shuffles the question order **and** the "
            f"position of the options, so you have to read and understand, not memorise a letter. "
            f"Pass mark **{PASS_PERCENT}%**."
        )
        st.button(f"Start practice exam ({len(BANK)} questions)", type="primary", width="stretch",
                  on_click=start_exam, args=("full",))
    with tab_type:
        st.markdown("Drill only the question types you want, e.g. just the tricky **multiple answer** ones.")
        types = st.multiselect(
            "Question types",
            options=list(POINTS),
            default=list(POINTS),
            format_func=TYPE_LABEL.get,
        )
        n = sum(counts[t] for t in types)
        st.button(f"Start drill ({n} questions)", type="primary", width="stretch",
                  disabled=n == 0, on_click=start_exam, args=("type", types))

    with st.expander("How it works"):
        st.markdown(
            "- **Single answer / True-False:** tap an option. It is checked instantly.\n"
            "- **Multiple answer:** select all options you think are correct, then tap **Submit answer**. "
            "You get the points only if your selection matches exactly, as in the real exam.\n"
            "- The correct answer is shown right after you answer.\n"
            f"- Scoring follows the real exam: {POINTS['single']} pts single, {POINTS['multi']}-5 pts multiple, "
            f"{POINTS['tf']} pts true/false ({sum(q_points(q) for q in BANK.values())} points in total).\n"
            "- **Restart** gives you a new order of questions *and* of options (A/B/C/D move around).\n"
            "- Your progress is private to your browser tab. Refreshing the page starts over."
        )
    footer()


def render_answered(pos: int, item: dict, q: dict) -> None:
    picked = set(ss().answers[pos])
    correct = set(q["answer"])
    for disp, orig in enumerate(item["order"]):
        text = esc(q["options"][orig])
        letter = LETTERS[disp]
        if orig in correct and orig in picked:
            cls, tag = "ok", "Your answer ✓"
        elif orig in picked:
            cls, tag = "bad", "Your answer ✗"
        elif orig in correct:
            cls, tag = ("miss", "Correct answer") if q["type"] == "multi" or picked else ("ok", "Correct")
        else:
            cls, tag = "dim", ""
        tag_html = f'<span class="tag">{tag}</span>' if tag else ""
        st.markdown(
            f'<div class="np-opt {cls}"><span class="l">{letter}</span>'
            f'<span class="t">{text}</span>{tag_html}</div>',
            unsafe_allow_html=True,
        )

    right = letters_for(q["answer"], item["order"])
    pts = q_points(q)
    if is_correct(pos):
        st.markdown(
            f'<div class="np-fb ok">✅ Correct! +{pts} points<small>Answer: {right}</small></div>',
            unsafe_allow_html=True,
        )
    else:
        texts = "; ".join(esc(q["options"][i]) for i in sorted(q["answer"], key=item["order"].index))
        st.markdown(
            f'<div class="np-fb bad">❌ Not quite. Correct answer: {right}'
            f"<small>{texts}</small></div>",
            unsafe_allow_html=True,
        )


def render_unanswered(pos: int, item: dict, q: dict) -> None:
    run = ss().run
    if q["type"] == "multi":
        sel = ss().pending.get(pos, set())
        for disp, orig in enumerate(item["order"]):
            mark = "☑" if orig in sel else "☐"
            st.button(
                f"{mark}  {LETTERS[disp]}.  {md_label(q['options'][orig])}",
                key=f"m{int(orig in sel)}_{run}_{pos}_{orig}",  # m1_ = selected (styled in CSS)
                width="stretch",
                on_click=toggle_multi,
                args=(pos, orig),
            )
        st.button(
            f"Submit answer ({len(sel)} selected)",
            key=f"sub_{run}_{pos}",
            type="primary",
            width="stretch",
            disabled=not sel,
            on_click=submit_multi,
            args=(pos,),
        )
    else:
        for disp, orig in enumerate(item["order"]):
            label = q["options"][orig] if q["type"] == "tf" else f"{LETTERS[disp]}.  {q['options'][orig]}"
            st.button(
                md_label(label),
                key=f"s_{run}_{pos}_{orig}",
                width="stretch",
                on_click=answer_single,
                args=(pos, orig),
            )


def view_exam() -> None:
    s = ss()
    total = len(s.exam)
    pos = s.idx
    item = s.exam[pos]
    q = BANK[item["qid"]]
    answered = len(s.answers)

    got, _, _ = score()
    st.markdown(
        f'<div class="np-top"><span class="np-chip {q["type"]}">{TYPE_LABEL[q["type"]]}'
        f' · {q_points(q)} pts</span>'
        f'<span class="np-count">Question {pos + 1} / {total} · Answered {answered} · Score {got}</span></div>',
        unsafe_allow_html=True,
    )
    st.progress(answered / total)

    hint = "Select all correct answers, then submit." if q["type"] == "multi" else ""
    note = f'<div class="hint">📎 {esc(q["note"])}</div>' if q.get("note") else ""
    hint_html = f'<div class="hint">{hint}</div>' if hint else ""
    st.markdown(
        f'<div class="np-q"><div class="text"><span class="num">{pos + 1}.</span>{esc(q["question"])}</div>'
        f"{note}{hint_html}</div>",
        unsafe_allow_html=True,
    )

    if pos in s.answers:
        render_answered(pos, item, q)
    else:
        render_unanswered(pos, item, q)

    c1, c2 = st.columns(2)
    c1.button("← Previous", key=f"prev_{s.run}", width="stretch", disabled=pos == 0,
              on_click=goto, args=(pos - 1,))
    if pos < total - 1:
        c2.button("Next →", key=f"next_{s.run}", width="stretch", on_click=goto, args=(pos + 1,))
    elif answered == total:
        c2.button("See final score 🏁", key=f"fin_{s.run}", type="primary", width="stretch", on_click=finish)
    else:
        c2.button("Next →", key=f"next_{s.run}", width="stretch", disabled=True)

    if answered == total and pos < total - 1:
        st.button("All questions answered! See final score 🏁", key=f"fin2_{s.run}", type="primary",
                  width="stretch", on_click=finish)

    with st.expander(f"Question map · {answered}/{total} answered"):
        def fmt(n: int) -> str:
            p = n - 1
            if p in s.answers:
                return f"{n} {'✓' if is_correct(p) else '✗'}"
            return str(n)

        st.pills("Jump to question", options=list(range(1, total + 1)), format_func=fmt,
                 key=f"jump_{s.run}", on_change=on_jump, label_visibility="collapsed")
        st.caption("✓ correct · ✗ wrong · plain = not answered yet")

    with st.expander("Exam options"):
        a, b, c = st.columns(3)
        a.button("🔀 Restart", key=f"rs_{s.run}", width="stretch", on_click=restart,
                 help="New question order and new option order")
        b.button("🏁 Finish", key=f"fn_{s.run}", width="stretch", on_click=finish,
                 help="Unanswered questions count as wrong")
        c.button("🏠 Home", key=f"hm_{s.run}", width="stretch", on_click=go_home)
    footer()


def view_result() -> None:
    s = ss()
    got, total, correct = score()
    pct = round(100 * got / total) if total else 0
    passed = pct >= PASS_PERCENT
    color = "var(--np-ok)" if passed else "var(--np-bad)"
    elapsed = fmt_duration((s.finished_at or time.time()) - s.started)
    unanswered = len(s.exam) - len(s.answers)

    if passed:
        st.balloons()
    st.markdown(
        f"""
        <div class="np-score">
          <div class="np-ring" style="--p:{pct};--c:{color}"><div><div><b>{pct}%</b><br>
            <span>{got} / {total} pts</span></div></div></div>
          <div>
            <p class="np-verdict {'pass' if passed else 'fail'}">{'Passed 🎉' if passed else 'Keep practising 💪'}</p>
            <p class="np-kv">✅ Correct: <b>{correct}</b> / {len(s.exam)}</p>
            <p class="np-kv">❌ Wrong: <b>{len(s.answers) - correct}</b> · ⏭ Unanswered: <b>{unanswered}</b></p>
            <p class="np-kv">⏱ Time: <b>{elapsed}</b> · Pass mark {PASS_PERCENT}%</p>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("#### Breakdown by type")
    cols = st.columns(3)
    for col, qtype in zip(cols, POINTS):
        positions = [p for p, it in enumerate(s.exam) if BANK[it["qid"]]["type"] == qtype]
        ok = sum(1 for p in positions if is_correct(p))
        col.metric(TYPE_LABEL[qtype], f"{ok}/{len(positions)}" if positions else "-")

    a, b = st.columns(2)
    a.button("🔀 Restart", type="primary", help="New question order and new option order", width="stretch", on_click=restart)
    b.button("🏠 Home", width="stretch", on_click=go_home)

    wrong = [p for p in range(len(s.exam)) if not is_correct(p)]
    st.markdown(f"#### Review mistakes ({len(wrong)})")
    if not wrong:
        st.success("Perfect score. No mistakes to review!")
    for p in wrong:
        item = s.exam[p]
        q = BANK[item["qid"]]
        short = q["question"] if len(q["question"]) <= 90 else q["question"][:87] + "..."
        with st.expander(f"Q{p + 1}. {short}"):
            st.markdown(f'<div class="np-q"><div class="text">{esc(q["question"])}</div></div>',
                        unsafe_allow_html=True)
            if p in s.answers:
                render_answered(p, item, q)
            else:
                st.caption("Not answered")
                right = letters_for(q["answer"], item["order"])
                for disp, orig in enumerate(item["order"]):
                    cls = "ok" if orig in q["answer"] else "dim"
                    st.markdown(
                        f'<div class="np-opt {cls}"><span class="l">{LETTERS[disp]}</span>'
                        f'<span class="t">{esc(q["options"][orig])}</span></div>',
                        unsafe_allow_html=True,
                    )
                st.markdown(f'<div class="np-fb bad">Correct answer: {right}</div>', unsafe_allow_html=True)
    footer()


def footer() -> None:
    st.markdown(
        f'<div class="np-foot">© {COMPANY} · {APP_NAME} for {EXAM_NAME}. '
        "Independent practice tool, not affiliated with Huawei.</div>",
        unsafe_allow_html=True,
    )


# --------------------------------------------------------------------------- router
stage = ss().get("stage", "home")
if stage == "exam" and ss().get("exam"):
    view_exam()
elif stage == "result" and ss().get("exam"):
    view_result()
else:
    view_home()
