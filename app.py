"""HCCDA-AI Practice Portal by Neural ThinkPad: entry point and navigation.

Pages live in views/, shared UI in ui.py, exam state in logic.py and the AI providers in tutor.py.
Everything a student does is kept in st.session_state for their browser session only.
"""

from __future__ import annotations

import streamlit as st

import logic as L
import ui
from views import bank, dashboard, exam, practice, progress, results, revision, settings, tutor_dock, tutor_page
import importlib

import reload_guard

# After a new commit is pulled into a running app, bring already-imported modules (and the question bank) up to
# date, dependencies first. app.py itself runs fresh each time, so it reloads the guard too.
importlib.reload(reload_guard)
reload_guard.refresh(["tutor", "logic", "ui", "views.tutor_page", "views.tutor_dock", "views.bank", "views.dashboard",
                      "views.exam", "views.practice", "views.progress", "views.revision", "views.results",
                      "views.settings"], data_files=[L.DATA_FILE])

st.set_page_config(
    page_title="HCCDA-AI Practice Portal · Neural ThinkPad",
    page_icon=str(ui.LOGO_MARK) if ui.LOGO_MARK.exists() else "🧠",
    layout="wide",
    initial_sidebar_state="auto",
)
L.init_state()
ui.apply_theme()
if ui.LOGO_WIDE.exists():
    st.logo(str(ui.LOGO_WIDE), icon_image=str(ui.LOGO_MARK), size="large")

PAGES = {
    "dashboard": st.Page(dashboard.render, title="Dashboard", icon=":material/space_dashboard:", url_path="dashboard",
                         default=True),
    "practice": st.Page(practice.render_practice, title="Practice Exams", icon=":material/quiz:", url_path="practice"),
    "mock": st.Page(practice.render_mock, title="Mock Exams", icon=":material/timer:", url_path="mock"),
    "bank": st.Page(bank.render_bank, title="Question Bank", icon=":material/menu_book:", url_path="bank"),
    "progress": st.Page(progress.render_progress, title="My Progress", icon=":material/insights:", url_path="progress"),
    "bookmarks": st.Page(bank.render_bookmarks, title="Bookmarks", icon=":material/bookmark:", url_path="bookmarks"),
    "mistakes": st.Page(bank.render_mistakes, title="Mistake Notebook", icon=":material/edit_note:",
                        url_path="mistakes"),
    "tutor": st.Page(tutor_page.render, title="AI Tutor", icon=":material/smart_toy:", url_path="tutor"),
    "revision": st.Page(revision.render, title="Quick Revision", icon=":material/bolt:", url_path="revision"),
    "plan": st.Page(progress.render_study_plan, title="Study Plan", icon=":material/calendar_month:", url_path="plan"),
    "settings": st.Page(settings.render, title="Settings", icon=":material/settings:", url_path="settings"),
    "exam": st.Page(exam.render, title="Current Exam", icon=":material/play_circle:", url_path="exam"),
    "results": st.Page(results.render, title="Results", icon=":material/emoji_events:", url_path="results"),
}
MENU = ["dashboard", "practice", "mock", "bank", "progress", "bookmarks", "mistakes", "tutor", "revision", "plan",
        "settings"]

stage = L.ss().get("stage")
session = ["exam"] if stage == "exam" else ["results"] if stage == "result" else []
nav = st.navigation({"Menu": [PAGES[k] for k in MENU],
                     **({"Current session": [PAGES[k] for k in session]} if session else {})})

target = L.ss().pop("goto", None)  # set by button callbacks (they run before this line)
if target in PAGES and (target in MENU or target in session):
    st.switch_page(PAGES[target])

current = next((k for k, p in PAGES.items() if p.url_path == nav.url_path), "dashboard")
if L.ss().get("_page") not in (None, current):
    # On phones, close the sidebar after a page change (Streamlit leaves it open over the content).
    with st.sidebar, st.container(key="sb_autoclose"):  # in the sidebar so it never shifts the page layout
        st.iframe(f"""<script>/* {current} */
          setTimeout(() => {{
            const w = window.parent, d = w.document, bar = d.querySelector('section[data-testid="stSidebar"]');
            if (w.innerWidth <= 768 && bar && bar.getAttribute('aria-expanded') === 'true') {{
              const b = d.querySelector('[data-testid="stSidebarCollapseButton"] button'); if (b) b.click();
            }}
          }}, 150);</script>""", height=1)
L.ss()._page = current

with st.sidebar:
    ui.html_block(f'<div class="np-side-note">{ui.icon("lock")} Session-only: progress and your AI key are deleted when you close '
                  "or refresh this tab.</div>")
nav.run()
tutor_dock.render(current)  # floating AI Tutor chat (button bottom-right) on every page but the Tutor page
