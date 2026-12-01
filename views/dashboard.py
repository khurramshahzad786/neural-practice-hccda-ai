"""Dashboard: hero, key numbers, continue/quick actions and the source overview."""

from __future__ import annotations

import streamlit as st

import logic as L
import ui


def go(page: str) -> None:
    L.ss().goto = page


def start_default_mock() -> None:
    s = L.ss()
    src = s.settings["default_source"]
    L.start_exam(f"Mock exam · {L.SOURCE_BY_KEY[src]['name']}", [src], mode="mock", real_mix=True)


def render() -> None:
    s = L.ss()
    ui.page_header("Dashboard", "Your HCCDA-AI preparation at a glance.")
    sections = L.section_keys()
    ui.html_block(f"""
        <div class="np-hero">
          <div class="np-hero-copy">
            <span class="np-pill">HCCDA-AI</span>
            <h1>Huawei HCCDA-AI<br>Practice Portal</h1>
            <p>Free practice for the Huawei HCCDA-AI certification. Instant feedback, explanations, timed mock
            exams, an AI tutor and a final score at the end.</p>
          </div>
          <div class="np-hero-art">{ui.mark_img("np-hero-logo")}</div>
        </div>""")
    with st.container(key="row_hero_actions"):
        a, b, _ = st.columns([1, 1, 2])
        a.button("▶  Start Practice", key="dash_practice", type="primary", width="stretch", on_click=go,
                 args=("practice",))
        b.button("⏱  Take Mock Exam", key="dash_mock", width="stretch", on_click=start_default_mock)

    best = max((h["pct"] for h in s.history), default=None)
    ui.stat_row([
        ui.stat_card("📚", str(len(L.BANK)), "Total questions", "blue"),
        ui.stat_card("🗂️", str(len(sections)), "Question sources", "green"),
        ui.stat_card("🧩", "3", "Question types", "violet"),
        ui.stat_card("🏆", f"{best}%" if best is not None else "–", "Your best score", "amber"),
    ])

    if s.stage == "exam" and s.get("exam"):
        with st.container(border=True, key="dash_continue"):
            c1, c2 = st.columns([3, 1], vertical_alignment="center")
            c1.markdown(f"**Exam in progress:** {ui.esc(s.exam_title)} · {len(s.answers)}/{len(s.exam)} answered")
            c2.button("Continue →", key="dash_resume", type="primary", width="stretch", on_click=go, args=("exam",))

    st.markdown("#### Quick actions")
    tutor_ok = bool(s.get("tutor_key"))
    actions = [
        ("🔎", "Question Bank", f"Browse all {len(L.BANK)} questions with answers", "bank"),
        ("📝", "Mistake Notebook", f"{len(s.mistakes)} question(s) to revisit", "mistakes"),
        ("🔖", "Bookmarks", f"{len(s.bookmarks)} saved question(s)", "bookmarks"),
        ("🤖", "AI Tutor", "Connected · ask anything" if tutor_ok else "Add your API key to start", "tutor"),
    ]
    cols = st.columns(4)
    for col, (icon, title, text, page) in zip(cols, actions):
        with col.container(border=True, key=f"qa_{page}"):
            st.markdown(f'<div class="np-qa"><span>{icon}</span><b>{title}</b><p>{ui.esc(text)}</p></div>',
                        unsafe_allow_html=True)
            st.button("Open", key=f"qa_btn_{page}", width="stretch", on_click=go, args=(page,))

    st.markdown("#### Question sources")
    rows = []
    for key in sections:
        src = L.SOURCE_BY_KEY[key]
        n = len(L.select_ids([key]))
        rows.append(f'<div class="np-srcrow"><span class="ic">{ui.SOURCE_ICON.get(key, "📄")}</span>'
                    f'<div><b>{ui.esc(src["name"])}</b><small>{n} questions</small></div>{ui.source_badge(key)}</div>')
    ui.html_block(f'<div class="np-srclist">{"".join(rows)}</div>')
    ui.footer()
