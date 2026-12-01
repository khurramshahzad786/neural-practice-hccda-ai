"""Settings: general preferences, appearance, AI Tutor connection and privacy/data controls."""

from __future__ import annotations

import streamlit as st

import logic as L
import ui
from views import tutor_page
from views.practice import COUNTS, MODES


def _set(name: str, widget_key: str) -> None:
    L.ss().settings[name] = L.ss()[widget_key]


def _set_theme() -> None:
    L.ss().theme_mode = L.ss().set_theme


def _clear_all() -> None:
    L.clear_study_data()
    tutor_page.remove_key()
    L.ss().tutor_msgs = []
    L.ss().pop("tutor_ask", None)
    L.ss().settings_notice = "All session data and the API key were cleared."


def render() -> None:
    s = L.ss()
    cfg = s.settings
    ui.page_header("Settings", "Customise your learning experience.", crumb="Settings", art="settings")
    general, appearance, ai, privacy = st.tabs([":material/tune: General", ":material/palette: Appearance",
                                                 ":material/smart_toy: AI Tutor", ":material/lock: Privacy & data"])

    with general:
        keys = L.section_keys()
        st.selectbox("Default question source", keys, index=keys.index(cfg["default_source"])
                     if cfg["default_source"] in keys else 0, key="set_src",
                     format_func=lambda k: L.SOURCE_BY_KEY[k]["name"], on_change=_set, args=("default_source", "set_src"))
        st.radio("Exam mode preference", list(MODES), index=list(MODES).index(cfg["mode"]), key="set_mode",
                 format_func=MODES.get, on_change=_set, args=("mode", "set_mode"))
        st.segmented_control("Questions per session", COUNTS, default=cfg["per_session"], key="set_count",
                             format_func=lambda n: "All" if n == 0 else str(n), on_change=_set,
                             args=("per_session", "set_count"))
        st.slider("Mock exam timer (minutes)", 10, 180, cfg["mock_minutes"], step=5, key="set_minutes",
                  on_change=_set, args=("mock_minutes", "set_minutes"),
                  help="Default 60 minutes for a theory-only mock. The official HCCDA-AI exam (theory + lab) is 180 minutes in total.")
        st.toggle("Show explanations after each answer", value=cfg["show_explanations"], key="set_expl",
                  on_change=_set, args=("show_explanations", "set_expl"))

    with appearance:
        options = ["light", "dark", "system"]
        st.radio("Theme", options, index=options.index(ui.theme()), key="set_theme", horizontal=True,
                 format_func={"light": ":material/light_mode: Light", "dark": ":material/dark_mode: Dark",
                              "system": ":material/computer: System"}.get, on_change=_set_theme)
        st.caption("System follows your device's light/dark setting. You can also switch with the light/dark control at the top "
                   "of each page.")

    with ai:
        tutor_page.ai_setup()

    with privacy:
        st.markdown(
            "- **No account, no database.** Your progress, bookmarks, mistakes, chat and API key are kept in this "
            "app's server memory for your browser session only.\n"
            "- **Closing or refreshing the tab deletes everything.** Next time, add your API key again.\n"
            "- **Your API key** is never shown, logged or saved to disk, and is only sent to the AI provider you chose.\n"
            f"- **Right now:** {len(s.history)} finished session(s), {len(s.bookmarks)} bookmark(s), "
            f"{len(s.mistakes)} mistake(s), API key {'saved' if s.get('tutor_key') else 'not set'}.")
        st.button("Clear all my data now", key="set_clear", type="primary", icon=":material/delete:", on_click=_clear_all)
        if s.get("settings_notice"):
            st.success(s.pop("settings_notice"))
    ui.footer()
