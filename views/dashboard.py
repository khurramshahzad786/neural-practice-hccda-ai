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
            <h1>Huawei HCCDA-AI Practice Portal</h1>
            <p>Free practice for the Huawei HCCDA-AI certification. Instant feedback, explanations, timed mock
            exams, an AI tutor and a final score at the end.</p>
          </div>
          <div class="np-hero-art">{ui.mark_img("np-hero-logo")}</div>
        </div>""")
    with st.container(key="row_hero_actions"):
        a, b, _ = st.columns([1, 1, 2])
        a.button("Start Practice", key="dash_practice", type="primary", width="stretch", icon=":material/play_arrow:",
                 on_click=go,
                 args=("practice",))
        b.button("Take Mock Exam", key="dash_mock", width="stretch", icon=":material/timer:", on_click=start_default_mock)

    best = max((h["pct"] for h in s.history), default=None)
    ui.stat_row([
        ui.stat_card("quiz", str(len(L.BANK)), "Total questions", "blue"),
        ui.stat_card("source", str(len(sections)), "Question sources", "green"),
        ui.stat_card("category", "3", "Question types", "violet"),
        ui.stat_card("emoji_events", f"{best}%" if best is not None else "–", "Your best score", "amber"),
    ])

    if s.stage == "exam" and s.get("exam"):
        with st.container(border=True, key="dash_continue"):
            c1, c2 = st.columns([3, 1], vertical_alignment="center")
            c1.markdown(f"**Exam in progress:** {ui.esc(s.exam_title)} · {len(s.answers)}/{len(s.exam)} answered")
            c2.button("Continue →", key="dash_resume", type="primary", width="stretch", on_click=go, args=("exam",))

    st.markdown("##### Quick actions")
    tutor_ok = bool(s.get("tutor_key"))
    actions = [
        ("manage_search", "Question Bank", f"All {len(L.BANK)} questions with answers", "bank"),
        ("edit_note", "Mistake Notebook", f"{len(s.mistakes)} question(s) to revisit", "mistakes"),
        ("bookmarks", "Bookmarks", f"{len(s.bookmarks)} saved question(s)", "bookmarks"),
        ("smart_toy", "AI Tutor", "Connected · ask anything" if tutor_ok else "Add your API key to start", "tutor"),
    ]
    cols = st.columns(4)
    for col, (icon, title, text, page) in zip(cols, actions):
        with col.container(border=True, key=f"qa_{page}"):
            st.markdown(f'<div class="np-qa"><span class="qa-ic">{ui.icon(icon)}</span><div><b>{title}</b><p>{ui.esc(text)}</p></div>'
                        f'{ui.icon("chevron_right", "chev")}</div>', unsafe_allow_html=True)
            # invisible button stretched over the whole tile (the tile itself is the click target)
            st.button(f"Open {title}", key=f"qa_btn_{page}", width="stretch", on_click=go, args=(page,))

    st.markdown("##### Question sources")
    rows = []
    for key in sections:
        src = L.SOURCE_BY_KEY[key]
        n = len(L.select_ids([key]))
        rows.append(f'<div class="np-srcrow"><span class="ic">{ui.icon(ui.SOURCE_ICON.get(key, "description"))}</span>'
                    f'<div><b>{ui.esc(src["name"])}</b><small>{n} questions</small></div>{ui.source_badge(key)}</div>')
    ui.html_block(f'<div class="np-srclist">{"".join(rows)}</div>')
    ui.footer()
