"""Question Bank, Bookmarks and Mistake Notebook: browse questions with answers and practise saved ones."""

from __future__ import annotations

import re

import streamlit as st

import logic as L
import ui
from views import tutor_dock, tutor_page

PAGE_SIZE = 15


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower())


def question_list(ids: list[str], key: str, show_answers: bool, note: dict[str, str] | None = None) -> None:
    """Paged list of question cards with answers and a bookmark button."""
    pages = max(1, -(-len(ids) // PAGE_SIZE))
    page = st.session_state.get(f"{key}_page", 1)
    page = min(max(page, 1), pages)
    chunk = ids[(page - 1) * PAGE_SIZE: page * PAGE_SIZE]
    locked = tutor_page._mock_running()  # no tutor help on questions while a mock exam is running
    for qid in chunk:
        q = L.BANK[qid]
        with st.container(border=True, key=f"{key}_card_{qid}"):
            extra = f" · {note[qid]}" if note and qid in note else ""
            ui.html_block(ui.question_card(qid + extra, q))
            if show_answers:
                rows = [ui.option_row(ui.LETTERS[i], o, "ok" if i in q["answer"] else "dim",
                                      "Correct" if i in q["answer"] else "") for i, o in enumerate(q["options"])]
                ui.html_block("".join(rows) + ui.explanation_block(q))
            saved = qid in L.ss().bookmarks
            with st.container(horizontal=True, key=f"row_{key}_acts_{qid}"):
                st.button("Remove bookmark" if saved else "Bookmark", key=f"{key}_bm_{qid}", icon=":material/bookmark:",
                          on_click=L.toggle_bookmark, args=(qid,))
                st.button("Explain with AI Tutor", key=f"{key}_ai_{qid}", icon=":material/smart_toy:",
                          on_click=tutor_dock.explain, args=(qid,), disabled=locked,
                          help="Available after you submit your mock exam" if locked else
                          "Get an explanation in the AI Tutor chat without leaving this page")
    if pages > 1:
        with st.container(key=f"row_{key}_pager"):
            c1, c2, c3 = st.columns([1, 2, 1], vertical_alignment="center")
            c1.button("← Prev", key=f"{key}_prev", width="stretch", disabled=page == 1,
                      on_click=lambda: st.session_state.__setitem__(f"{key}_page", page - 1))
            c2.markdown(f'<div class="np-pager">Page {page} of {pages} · {len(ids)} questions</div>',
                        unsafe_allow_html=True)
            c3.button("Next →", key=f"{key}_next", width="stretch", disabled=page == pages,
                      on_click=lambda: st.session_state.__setitem__(f"{key}_page", page + 1))


def render_bank() -> None:
    ui.page_header("Question Bank", "Search and study every question with its answer and explanation.",
                   crumb="Question Bank", art="quiz")
    with st.container(key="row_bank_filters"):
        c1, c2, c3 = st.columns([2.2, 1.6, 1.2])
        query = c1.text_input("Search", key="bank_q", placeholder="Search questions, options, topics…")
        sources = c2.multiselect("Sources", L.section_keys(), key="bank_src",
                                 format_func=lambda k: L.SOURCE_BY_KEY[k]["name"], placeholder="All sources")
        types = c3.multiselect("Types", L.TYPES, key="bank_types", format_func=ui.TYPE_LABEL.get,
                               placeholder="All types")
    show = st.toggle("Show answers and explanations", value=True, key="bank_show")
    ids = L.select_ids(sources or None, types or None)
    if query.strip():
        needle = _norm(query.strip())
        ids = [qid for qid in ids if needle in _norm(" ".join([L.BANK[qid]["question"], *L.BANK[qid]["options"],
                                                                L.BANK[qid].get("explanation", "")]))]
    if not ids:
        ui.empty_state("search_off", "No questions found", "Try a different search or clear the filters.")
    else:
        if st.session_state.get("_bank_sig") != (query, tuple(sources), tuple(types)):
            st.session_state["_bank_sig"] = (query, tuple(sources), tuple(types))
            st.session_state["bank_page"] = 1
        question_list(ids, "bank", show)
    ui.footer()


def render_bookmarks() -> None:
    s = L.ss()
    ui.page_header("Bookmarks", "Questions you saved during exams or in the Question Bank.", crumb="Bookmarks", art="bookmarks")
    ids = [qid for qid in L.BANK if qid in s.bookmarks]
    if not ids:
        ui.empty_state("bookmark", "No bookmarks yet", "Tap Bookmark on any question to save it here. Bookmarks last "
                       "for this browser session.")
    else:
        st.button(f"Practise my {len(ids)} bookmarked question(s)", key="bm_practice", type="primary",
                  icon=":material/play_arrow:",
                  on_click=L.start_exam, kwargs=dict(title="Bookmarked questions", ids=ids))
        question_list(ids, "bm", True)
    ui.footer()


def render_mistakes() -> None:
    s = L.ss()
    ui.page_header("Mistake Notebook", "Every question you answered wrong. Answer it correctly once to clear it.",
                   crumb="Mistake Notebook", art="edit_note")
    ids = sorted((qid for qid in s.mistakes if qid in L.BANK), key=lambda q: -s.mistakes[q])
    if not ids:
        ui.empty_state("task_alt", "No mistakes recorded", "Finish an exam and any wrong answers will appear here.")
    else:
        st.button(f"Practise my {len(ids)} mistake(s)", key="mk_practice", type="primary", icon=":material/play_arrow:",
                  on_click=L.start_exam, kwargs=dict(title="Mistake Notebook practice", ids=ids))
        notes = {qid: f"wrong {s.mistakes[qid]}×" for qid in ids}
        question_list(ids, "mk", True, notes)
    ui.footer()
