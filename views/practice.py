"""Practice Exams (choose a source + mode) and Mock Exams (timed, real 30-question format)."""

from __future__ import annotations

import streamlit as st

import logic as L
import ui

MODES = {"practice": "📖 Practice mode · instant feedback", "mock": "⏱ Mock exam · timed, results at the end"}
COUNTS = [0, 10, 20, 30, 50]


def _source_cards(state_key: str, include_all: bool) -> str:
    s = L.ss()
    keys = L.section_keys() + (["all"] if include_all else [])
    if s.get(state_key) not in keys:
        s[state_key] = s.settings["default_source"] if s.settings["default_source"] in keys else keys[0]
    chosen = s[state_key]
    cols = st.columns(3)
    for i, key in enumerate(keys):
        if key == "all":
            name, desc, n, badge = "All sources", "Every unique question from every source, mixed.", len(L.BANK), ""
            icon = "🌐"
        else:
            src = L.SOURCE_BY_KEY[key]
            name, desc, n, badge = src["name"], src["description"], len(L.select_ids([key])), ui.source_badge(key)
            icon = ui.SOURCE_ICON.get(key, "📄")
        on = key == chosen
        with cols[i % 3].container(border=True, key=f"srccard_{'on' if on else 'off'}_{state_key}_{key}"):
            short = desc if len(desc) <= 110 else desc[:107] + "…"
            st.markdown(f'<div class="np-srccard"><div class="top"><span class="ic">{icon}</span>'
                        f'{"<span class=check>✓</span>" if on else ""}</div><b>{ui.esc(name)}</b>'
                        f'<p>{ui.esc(short)}</p><div class="meta">{n} questions {badge}</div></div>',
                        unsafe_allow_html=True)
            st.button("Selected" if on else "Select", key=f"pick_{state_key}_{key}", width="stretch",
                      type="primary" if on else "secondary",
                      on_click=lambda k=key: L.ss().__setitem__(state_key, k))
    return chosen


def render_practice() -> None:
    s = L.ss()
    ui.page_header("Choose a Question Source", "Select a question bank and an exam mode to start practising.",
                   crumb="Practice Exams")
    chosen = _source_cards("practice_source", include_all=True)
    sources = None if chosen == "all" else [chosen]

    st.markdown("##### Exam mode")
    with st.container(key="row_mode"):
        mode = st.segmented_control("Exam mode", list(MODES), format_func=MODES.get, key="practice_mode",
                                    default=s.settings["mode"], label_visibility="collapsed", width="stretch")
    mode = mode or s.settings["mode"]
    c1, c2 = st.columns([2, 1])
    with c1:
        types = st.multiselect("Question types", L.TYPES, default=L.TYPES, format_func=ui.TYPE_LABEL.get,
                               key="practice_types")
    with c2:
        default_n = s.settings["per_session"] if s.settings["per_session"] in COUNTS else 0
        count = st.selectbox("Questions", COUNTS, index=COUNTS.index(default_n), key="practice_count",
                             format_func=lambda n: "All" if n == 0 else str(n))
    pool = L.select_ids(sources, types)
    n = min(count, len(pool)) if count else len(pool)
    title = f"{'Mock' if mode == 'mock' else 'Practice'} · {'All sources' if chosen == 'all' else L.SOURCE_BY_KEY[chosen]['name']}"
    note = f" · {s.settings['mock_minutes']} min timer" if mode == "mock" else ""
    st.button(f"▶  Start {'Mock Exam' if mode == 'mock' else 'Practice'} ({n} questions{note})", key="start_practice",
              type="primary", width="stretch", disabled=n == 0, on_click=L.start_exam,
              kwargs=dict(title=title, sources=sources, types=types, mode=mode, limit=count))
    ui.footer()


def render_mock() -> None:
    s = L.ss()
    ui.page_header("Mock Exams", "Simulate the real exam: timed, answers revealed only when you finish.",
                   crumb="Mock Exams")
    ui.html_block(f"""<div class="np-callout">
        <b>Real exam format</b> · 30 questions: 12 single-answer, 9 multiple-answer and 9 true/false, in that order.
        Timer: <b>{s.settings['mock_minutes']} minutes</b> (change it in Settings). You can change answers and flag
        questions until you submit. Pass mark {ui.PASS_PERCENT}%.</div>""")
    chosen = _source_cards("mock_source", include_all=True)
    sources = None if chosen == "all" else [chosen]
    pool = L.select_ids(sources)
    mix = {t: min(n, sum(L.BANK[q]["type"] == t for q in pool)) for t, n in L.REAL_EXAM_MIX.items()}
    total = sum(mix.values())
    name = "All sources" if chosen == "all" else L.SOURCE_BY_KEY[chosen]["name"]
    if total < 30:
        st.info(f"{name} has {mix['single']} single, {mix['multi']} multiple and {mix['tf']} true/false questions, "
                f"so this mock has {total} questions. Choose **All sources** for the full 30.")
    st.button(f"⏱  Start Mock Exam ({total} questions · {s.settings['mock_minutes']} min)", key="start_mock",
              type="primary", width="stretch", disabled=total == 0, on_click=L.start_exam,
              kwargs=dict(title=f"Mock exam · {name}", sources=sources, mode="mock", real_mix=True))
    ui.footer()
