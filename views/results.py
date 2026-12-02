"""Results: score summary, breakdowns and the answer review."""

from __future__ import annotations

import streamlit as st

import logic as L
import ui
from views import tutor_dock

REVIEW = {"all": "All", "correct": "Correct", "wrong": "Incorrect", "open": "Unanswered"}


def go(page: str) -> None:
    L.ss().goto = page


def ask_tutor(pos: int) -> None:
    item = L.ss().exam[pos]
    tutor_dock.explain(item["qid"], item["order"])  # opens the chat window on this screen


def _status(p: int) -> str:
    s = L.ss()
    if p not in s.answers:
        return "open"
    return "correct" if L.is_correct(p) else "wrong"


def _set_review(p: int) -> None:
    L.ss().review_pos = p


def _on_pick(widget_key: str, shown: list[int]) -> None:
    val = L.ss().get(widget_key)
    if val is not None:
        L.ss().review_pos = shown[int(val)]
    L.ss()[widget_key] = None


def summary() -> None:
    s = L.ss()
    got, total, correct = L.score()
    pct = round(100 * got / total) if total else 0
    passed = pct >= ui.PASS_PERCENT
    wrong = len(s.answers) - correct
    elapsed = L.fmt_duration((s.finished_at or s.started) - s.started)
    color = "var(--np-ok)" if passed else "var(--np-bad)"
    title = "Exam Passed" if passed else "Exam Completed"
    ui.html_block(f"""
        <div class="np-result">
          <div class="np-ring" style="--p:{pct};--c:{color}"><div><b>{pct}%</b><span>Score · {got}/{total} pts</span></div></div>
          <div class="np-result-body">
            <h3>{title}</h3>
            <p>{ui.esc(s.exam_title)} · pass mark {ui.PASS_PERCENT}%</p>
            <div class="np-kvs">
              <div><span>{ui.icon("list_alt")} Total questions</span><b>{len(s.exam)}</b></div>
              <div><span>{ui.icon("check_circle", "ok")} Correct answers</span><b class="ok">{correct}</b></div>
              <div><span>{ui.icon("cancel", "bad")} Incorrect answers</span><b class="bad">{wrong}</b></div>
              <div><span>{ui.icon("do_not_disturb_on")} Unanswered</span><b>{len(s.exam) - len(s.answers)}</b></div>
              <div><span>{ui.icon("schedule")} Time taken</span><b>{elapsed}</b></div>
            </div>
          </div>
        </div>""")
    with st.container(key="row_result_actions"):
        a, b, c, d = st.columns(4)
        a.button("Practice Again", key="res_again", type="primary", width="stretch", icon=":material/replay:",
                 on_click=L.restart,
                 help="Same source and mode, new question and option order")
        b.button("View Analytics", key="res_progress", width="stretch", icon=":material/insights:", on_click=go, args=("progress",))
        c.button("Mistake Notebook", key="res_mistakes", width="stretch", icon=":material/edit_note:", on_click=go, args=("mistakes",))
        d.button("Dashboard", key="res_home", width="stretch", icon=":material/space_dashboard:", on_click=go, args=("dashboard",))

    st.markdown("##### Breakdown")
    with st.container(key="row_breakdown"):
        cols = st.columns(3)
        for col, qtype in zip(cols, L.TYPES):
            ps = [p for p, it in enumerate(s.exam) if L.BANK[it["qid"]]["type"] == qtype]
            col.metric(ui.TYPE_LABEL[qtype], f"{sum(map(L.is_correct, ps))}/{len(ps)}" if ps else "–")


def review() -> None:
    s = L.ss()
    st.markdown("### Review Answers")
    counts = {k: sum(_status(p) == k for p in range(len(s.exam))) for k in REVIEW if k != "all"}
    counts["all"] = len(s.exam)
    flt = st.segmented_control("Show", list(REVIEW), key=f"revflt_{s.run}", default="wrong" if counts["wrong"] else "all",
                               format_func=lambda k: f"{REVIEW[k]} ({counts[k]})", label_visibility="collapsed",
                               width="stretch") or "all"
    shown = [p for p in range(len(s.exam)) if flt == "all" or _status(p) == flt]
    if not shown:
        ui.empty_state("filter_alt_off", "Nothing here", "No questions match this filter.")
        return
    if s.get("review_pos") not in shown:
        s.review_pos = shown[0]
    pos = s.review_pos
    left, right = st.columns([1, 2.6], gap="large")
    with left, st.container(border=True, key="review_list"):
        wkey = f"revpick_{s.run}_{flt}"
        st.pills("Questions", list(range(len(shown))), key=wkey, label_visibility="collapsed",
                 format_func=lambda i: f"Q{shown[i] + 1}", on_change=_on_pick, args=(wkey, shown))
        ui.html_block(ui.navigator_css(wkey, shown, pos, reveal=True))
    with right:
        item = s.exam[pos]
        q = L.BANK[item["qid"]]
        ui.html_block(ui.question_card(pos + 1, q))
        ui.render_revealed(s.answers.get(pos), item["order"], q)
        i = shown.index(pos)
        with st.container(key="row_review_nav"):
            c1, c2, c3 = st.columns(3)
            c1.button("← Previous", key=f"rv_prev_{s.run}", width="stretch", disabled=i == 0,
                      on_click=_set_review, args=(shown[max(i - 1, 0)],))
            c2.button("Explain with AI Tutor", key=f"rv_ask_{s.run}_{pos}", width="stretch", icon=":material/smart_toy:",
                      on_click=ask_tutor, args=(pos,))
            c3.button("Next →", key=f"rv_next_{s.run}", type="primary", width="stretch", disabled=i == len(shown) - 1,
                      on_click=_set_review, args=(shown[min(i + 1, len(shown) - 1)],))


def render() -> None:
    s = L.ss()
    if s.get("stage") != "result" or not s.get("exam"):
        ui.page_header("Results", crumb="Results", art="emoji_events")
        ui.empty_state("emoji_events", "No finished exam yet", "Your score and answer review appear here after an exam.")
        st.button("Go to Practice Exams", key="res_go_practice", type="primary", on_click=go, args=("practice",))
        return
    ui.page_header("Results", "Your score, breakdown and a full answer review.", crumb="Results", art="emoji_events")
    summary()
    review()
    ui.footer()
