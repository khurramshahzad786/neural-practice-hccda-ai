"""Exam screen: question + answers on the left, navigator on the right; timer, flags and text size."""

from __future__ import annotations

import streamlit as st

import logic as L
import ui
from views import tutor_dock

FILTERS = {"all": "All", "answered": "Done", "flagged": "Flag", "open": "Left"}


def go(page: str) -> None:
    L.ss().goto = page


def ask_tutor(pos: int) -> None:
    item = L.ss().exam[pos]
    tutor_dock.explain(item["qid"], item["order"])  # opens the chat window on this screen


def toggle_big() -> None:
    L.ss().font_big = not L.ss().get("font_big", False)


def on_jump(widget_key: str, shown: list[int]) -> None:
    val = L.ss().get(widget_key)
    if val is not None:
        L.goto(shown[int(val)])
    L.ss()[widget_key] = None


@st.fragment(run_every=1)
def countdown() -> None:
    left = L.time_left()
    if left is None:
        return
    if left <= 0 and L.ss().stage == "exam":
        L.finish()
        st.rerun(scope="app")
    warn = " warn" if left < 300 else ""
    ui.html_block(f'<div class="np-timer{warn}"><span>Time left</span><b>{L.fmt_clock(left)}</b></div>')


def header(pos: int, total: int) -> None:
    s = L.ss()
    with st.container(key="row_exam_head"):
        c1, c2, c3, c4, c5 = st.columns([4.6, 2, 0.8, 0.8, 1.4], vertical_alignment="center")
        mode = "Mock exam" if L.is_mock() else "Practice mode"
        c1.markdown(f'<div class="np-examtitle"><b>{ui.esc(s.exam_title)}</b><small>{mode} · Question {pos + 1} '
                    f'of {total}</small></div>', unsafe_allow_html=True)
        with c2:
            if L.is_mock():
                countdown()
        flagged = pos in s.flags
        c3.button("", icon=":material/flag:", key=f"flag_{s.run}", help="Flag this question for review",
                  on_click=L.toggle_flag, args=(pos,), type="primary" if flagged else "secondary")
        c4.button("A+" if not s.get("font_big") else "A−", key="font_btn", help="Larger or smaller text",
                  on_click=toggle_big)
        c5.button("Submit" if L.is_mock() else "Finish", key=f"fn_{s.run}", on_click=L.finish,
                  help="End the exam and see your score (unanswered questions count as wrong)")
    answered = len(s.answers)
    st.progress(answered / total, text=f"{answered} of {total} answered · {round(100 * answered / total)}%")


def question_panel(pos: int, total: int) -> None:
    s = L.ss()
    item = s.exam[pos]
    q = L.BANK[item["qid"]]
    big = bool(s.get("font_big"))
    hint = "Select all correct answers, then submit." if q["type"] == "multi" else ""
    if L.is_mock() and pos in s.answers:
        hint = (hint + " " if hint else "") + "Answer saved · you can still change it."
    with st.container(key="exam_main_big" if big else "exam_main"):
        ui.html_block(ui.question_card(pos + 1, q, hint, font_big=big))
        if L.reveal(pos):
            ui.render_revealed(s.answers.get(pos), item["order"], q, s.settings["show_explanations"])
        else:
            ui.render_choices(pos, item, q)

    with st.container(key="row_exam_nav"):
        c1, c2, c3 = st.columns([1, 1, 1])
        c1.button("← Previous", key=f"prev_{s.run}", width="stretch", disabled=pos == 0, on_click=L.goto,
                  args=(pos - 1,))
        bookmarked = item["qid"] in s.bookmarks
        c2.button("Saved" if bookmarked else "Bookmark", key=f"bm_{s.run}_{pos}", width="stretch",
                  icon=":material/bookmark_added:" if bookmarked else ":material/bookmark_add:",
                  on_click=L.toggle_bookmark, args=(item["qid"],))
        if pos < total - 1:
            c3.button("Next →", key=f"next_{s.run}", type="primary", width="stretch", on_click=L.goto,
                      args=(pos + 1,))
        else:
            c3.button("See results", key=f"fin_{s.run}", type="primary", width="stretch", icon=":material/flag_check:",
                      on_click=L.finish)

    can_ask = L.reveal(pos)
    st.button("Explain with AI Tutor", key=f"ask_{s.run}_{pos}", width="stretch", icon=":material/smart_toy:",
              type="primary" if can_ask else "secondary", disabled=not can_ask, on_click=ask_tutor, args=(pos,),
              help="Available after you answer (practice) or after you submit (mock exam)")


def navigator(pos: int, total: int) -> None:
    s = L.ss()
    reveal = not L.is_mock()
    with st.container(border=True, key="nav_panel"):
        ui.html_block('<div class="np-panel-title">Question Navigator</div>')
        flt = st.segmented_control("Filter", list(FILTERS), key=f"navflt_{s.run}", default="all",
                                   format_func=lambda k: f"{FILTERS[k]} {_count(k, total)}",
                                   label_visibility="collapsed") or "all"
        shown = [p for p in range(total) if _match(flt, p)]
        if not shown:
            st.caption("No questions in this filter.")
        else:
            wkey = f"jump_{s.run}_{flt}"
            st.pills("Jump to question", options=list(range(len(shown))), key=wkey,
                     format_func=lambda i: str(shown[i] + 1), on_change=on_jump, args=(wkey, shown),
                     label_visibility="collapsed")
            ui.html_block(ui.navigator_css(wkey, shown, pos, reveal))
        legend = ('<span class="ok"></span>Correct<span class="bad"></span>Wrong' if reveal
                  else '<span class="ans"></span>Answered')
        ui.html_block(f'<div class="np-legend"><span class="cur"></span>Current{legend}'
                      '<span class="flag"></span>Flagged<span></span>Unanswered</div>')


def _match(flt: str, p: int) -> bool:
    s = L.ss()
    return (flt == "all" or (flt == "answered" and p in s.answers) or (flt == "flagged" and p in s.flags)
            or (flt == "open" and p not in s.answers))


def _count(flt: str, total: int) -> int:
    return sum(_match(flt, p) for p in range(total))


def render() -> None:
    s = L.ss()
    if s.get("stage") != "exam" or not s.get("exam"):
        ui.page_header("Exam", crumb="Current Exam", art="assignment")
        ui.empty_state("assignment", "No exam in progress", "Start one from Practice Exams or Mock Exams.")
        st.button("Go to Practice Exams", key="exam_go_practice", type="primary", on_click=go, args=("practice",))
        return
    total, pos = len(s.exam), s.idx
    with ui.page_header("", crumb="Current Exam"):
        header(pos, total)
    main, side = st.columns([2.3, 1], gap="large")
    with main:
        question_panel(pos, total)
    with side:
        navigator(pos, total)
