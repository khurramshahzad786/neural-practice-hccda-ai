"""Practice Exams (choose a source + mode) and Mock Exams (timed, real 30-question format)."""

from __future__ import annotations

import streamlit as st

import logic as L
import ui

MODES = {"practice": ":material/school: Practice · instant feedback", "mock": ":material/timer: Mock · timed"}
COUNTS = [0, 10, 20, 30, 50]


def _source_cards(state_key: str, include_all: bool) -> str:
    s = L.ss()
    keys = L.section_keys() + (["all"] if include_all else [])
    if s.get(state_key) not in keys:
        s[state_key] = s.settings["default_source"] if s.settings["default_source"] in keys else keys[0]
    chosen = s[state_key]
    grid = st.container(key=f"srcgrid_{state_key}")
    per_row = 3 if len(keys) % 4 == 1 else 4  # never leave a single card alone on the last row
    for i, key in enumerate(keys):
        if i % per_row == 0:  # row by row, so phones (where columns stack) keep the same order as desktop
            cols = grid.columns(per_row)
        if key == "all":
            name, desc, n, badge, icon = ("All sources", "Every unique question from every source, mixed.",
                                          len(L.BANK), "", "hub")
        else:
            src = L.SOURCE_BY_KEY[key]
            name, desc, n, badge = src["name"], src["description"], len(L.select_ids([key])), ui.source_badge(key)
            icon = ui.SOURCE_ICON.get(key, "description")
        on = key == chosen
        with cols[i % per_row].container(border=True, key=f"srccard_{'on' if on else 'off'}_{state_key}_{key}"):
            st.markdown(f'<div class="np-srccard"><div class="top"><span class="ic">{ui.icon(icon)}</span><b>{ui.esc(name)}</b>'
                        f'{ui.icon("check_circle", "check") if on else ""}</div><p>{ui.esc(desc)}</p>'
                        f'<div class="meta">{n} questions {badge}</div></div>', unsafe_allow_html=True)
            # invisible button stretched over the whole card (see CSS: the card itself is the click target)
            st.button(f"Select {name}", key=f"pick_{state_key}_{key}", width="stretch",
                      on_click=lambda k=key: L.ss().__setitem__(state_key, k))
    return chosen


def render_practice() -> None:
    s = L.ss()
    ui.page_header("Choose a Question Source", "Select a question bank and an exam mode to start practising.",
                   crumb="Practice Exams", art="assignment")
    chosen = _source_cards("practice_source", include_all=True)
    sources = None if chosen == "all" else [chosen]

    with st.container(key="row_practice_controls"):
        c1, c2, c3, c4 = st.columns([2.3, 2.3, 0.8, 1.6], vertical_alignment="bottom")
        with c1:
            mode = st.segmented_control("Exam mode", list(MODES), format_func=MODES.get, key="practice_mode",
                                        default=s.settings["mode"], width="stretch")
        mode = mode or s.settings["mode"]
        with c2:
            types = st.pills("Question types", L.TYPES, selection_mode="multi", default=L.TYPES,
                             format_func={"single": "Single", "multi": "Multiple", "tf": "True/False"}.get,
                             key="practice_types", width="stretch") or []
        with c3:
            default_n = s.settings["per_session"] if s.settings["per_session"] in COUNTS else 0
            count = st.selectbox("Questions", COUNTS, index=COUNTS.index(default_n), key="practice_count",
                                 format_func=lambda n: "All" if n == 0 else str(n))
        pool = L.select_ids(sources, types)
        n = min(count, len(pool)) if count else len(pool)
        name = "All sources" if chosen == "all" else L.SOURCE_BY_KEY[chosen]["name"]
        title = f"{'Mock' if mode == 'mock' else 'Practice'} · {name}"
        note = f" · {s.settings['mock_minutes']} min" if mode == "mock" else ""
        c4.button(f"Start ({n} questions{note})", key="start_practice", type="primary", width="stretch",
                  icon=":material/play_arrow:",
                  disabled=n == 0, on_click=L.start_exam,
                  kwargs=dict(title=title, sources=sources, types=types, mode=mode, limit=count))
    ui.footer()


def render_mock() -> None:
    s = L.ss()
    ui.page_header("Mock Exams", "Simulate the real exam: timed, answers revealed only when you finish.",
                   crumb="Mock Exams", art="timer")
    ui.html_block(f"""<div class="np-callout"><b>Real exam format</b> · 30 questions (12 single, 9 multiple,
        9 true/false) · <b>{s.settings['mock_minutes']} min</b> timer (change in Settings) · change answers and flag
        questions until you submit · pass mark {ui.PASS_PERCENT}%.</div>""")
    chosen = _source_cards("mock_source", include_all=True)
    sources = None if chosen == "all" else [chosen]
    pool = L.select_ids(sources)
    mix = {t: min(n, sum(L.BANK[q]["type"] == t for q in pool)) for t, n in L.REAL_EXAM_MIX.items()}
    total = sum(mix.values())
    name = "All sources" if chosen == "all" else L.SOURCE_BY_KEY[chosen]["name"]
    if total < 30:
        st.info(f"{name} has {mix['single']} single, {mix['multi']} multiple and {mix['tf']} true/false questions, "
                f"so this mock has {total} questions. Choose **All sources** for the full 30.")
    st.button(f"Start Mock Exam ({total} questions · {s.settings['mock_minutes']} min)", key="start_mock",
              icon=":material/timer:",
              type="primary", width="stretch", disabled=total == 0, on_click=L.start_exam,
              kwargs=dict(title=f"Mock exam · {name}", sources=sources, mode="mock", real_mix=True))
    ui.footer()
