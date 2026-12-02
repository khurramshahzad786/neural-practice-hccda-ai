"""Floating AI Tutor: a button at the bottom-right of every page that opens a small chat window.

The window shares its conversation (tutor_msgs) and question context (tutor_ask) with the AI Tutor page, so the
history follows the student from page to page and survives minimising. "Explain" buttons on exam, results and
Question Bank questions send the question here, so the student reads the explanation and carries on without
leaving the screen. During a running mock exam it never receives question context.
"""

from __future__ import annotations

import streamlit as st

import logic as L
import tutor as T
import ui
from views import tutor_page as TP

EXPLAIN = "Explain this question: why the correct answer is right, and the key concept behind it."
QUICK = (
    (":material/help:", "Why are the others wrong?", "Why is each of the other options wrong?"),
    (":material/science:", "Similar question", "Give me one similar practice question, with its answer hidden "
                                               "until I reply."),
)


def explain(qid: str, order: list[int] | None = None) -> None:
    """Button callback: ask the tutor about one question and open the chat window on the current page."""
    s = L.ss()
    if TP._mock_running() or qid not in L.BANK:  # never discuss questions during a running mock exam
        return
    TP.init_tutor_state()
    s.tutor_ask = {"qid": qid, "order": order}
    text = L.BANK[qid]["question"]
    short = text if len(text) <= 90 else text[:90].rstrip() + "…"
    s.tutor_pending = (f"**Explain:** {short}", f"{TP.ask_context()}\n\nStudent request: {EXPLAIN}")
    s.tutor_dock_open = True


def _set_open(value: bool) -> None:
    L.ss().tutor_dock_open = value


def _go(page: str) -> None:
    L.ss().goto = page


def _head(connected: bool) -> None:
    s = L.ss()
    status = f"{T.PROVIDERS[s.tutor_provider]} · {s.tutor_model}" if connected else "Not connected"
    with st.container(key="row_dock_head"):
        c1, c2, c3, c4 = st.columns([5, 1, 1, 1], vertical_alignment="center")
        c1.markdown(f'<div class="np-dockhead">{ui.icon("smart_toy")}<div><b>AI Tutor</b>'
                    f'<small>{ui.esc(status)}</small></div></div>', unsafe_allow_html=True)
        c2.button("", key="dock_new", icon=":material/add_comment:", help="New chat", on_click=TP._clear_chat,
                  disabled=not connected)
        c3.button("", key="dock_full", icon=":material/open_in_full:", help="Open the full AI Tutor page",
                  on_click=_go, args=("tutor",))
        c4.button("", key="dock_min", icon=":material/remove:", help="Minimise (your chat is kept)",
                  on_click=_set_open, args=(False,))


def _context(ctx: str) -> None:
    s = L.ss()
    text = L.BANK[s.tutor_ask["qid"]]["question"]
    short = text if len(text) <= 110 else text[:110].rstrip() + "…"
    with st.container(key="dock_ctx"):
        ui.html_block(f'<div class="np-dockctx">{ui.icon("quiz")}<span><b>About:</b> {ui.esc(short)}</span></div>')
        with st.container(horizontal=True, key="row_dock_quick"):
            for i, (icon, label, prompt) in enumerate(QUICK):
                st.button(label, key=f"dq_{i}", icon=icon, on_click=TP._queue,
                          args=(prompt, f"{ctx}\n\nStudent request: {prompt}"))
            st.button("", key="dq_clear", icon=":material/close:", help="Stop discussing this question",
                      on_click=lambda: s.pop("tutor_ask", None))


def render(current_page: str) -> None:
    """Draw the floating button or the open chat window. Not shown on the AI Tutor page itself."""
    if current_page == "tutor":
        return
    TP.init_tutor_state()
    s = L.ss()
    if not s.get("tutor_dock_open"):
        st.button("AI Tutor", key="dock_fab", icon=":material/smart_toy:", on_click=_set_open, args=(True,),
                  help="Open the AI Tutor chat")
        return
    connected = bool(s.get("tutor_key"))
    with st.container(key="tutor_dock"):
        _head(connected)
        if not connected:  # the key form lives on the AI Tutor page (its widgets would clash on Settings)
            ui.html_block('<div class="np-docknote">Connect your own Gemini, OpenAI or Claude API key once, then ask '
                          "about any question from any screen. A question you already asked about is sent as soon "
                          "as you connect.</div>")
            st.button("Connect AI provider", key="dock_connect", type="primary", width="stretch",
                      icon=":material/key:", on_click=_go, args=("tutor",))
            return
        if TP._mock_running():
            ui.html_block(f'<div class="np-docknote lock">{ui.icon("lock")} Mock exam in progress: the tutor explains '
                          "general concepts only until you submit.</div>")
        ctx = TP.ask_context()
        if ctx:
            _context(ctx)
        body = st.container(height=330, autoscroll=True, key="dock_msgs")
        with body:
            if not s.tutor_msgs and not s.get("tutor_pending"):
                ui.html_block('<div class="np-docknote">Ask anything about HCCDA-AI, or press <b>Explain with AI '
                              "Tutor</b> on any answered question.</div>")
            for m in s.tutor_msgs:
                with st.chat_message(m["role"], avatar=":material/person:" if m["role"] == "user"
                                     else ":material/smart_toy:"):
                    st.markdown(m["display"])
        typed = st.chat_input("Ask the AI Tutor…", key="dock_input")
        pending = s.pop("tutor_pending", None)
        if typed or pending:
            with body:
                TP._respond(*((typed, typed) if typed else pending))
