"""AI Tutor chat, plus the API-key setup form (also used on the Settings page).

The key lives only in st.session_state["tutor_key"] for this browser session. It is never displayed, logged,
cached across users or written to disk, and it is deleted when the provider changes or the student removes it.
"""

from __future__ import annotations

import time

import streamlit as st

import logic as L
import tutor as T
import ui

PRIVACY = ("Your key is held in this app's server memory for your browser session only. It is never saved to disk "
           "or GitHub, never shown on screen, and only sent to the provider you chose. It is deleted when you close "
           "or refresh this tab, or when you press Remove key.")


# --------------------------------------------------------------------------- key setup
def _on_provider_change() -> None:
    s = L.ss()
    s.tutor_provider = s.tutor_provider_sel
    for k in ("tutor_key", "tutor_models", "tutor_model_pick", "tutor_test"):  # a key belongs to one provider
        s.pop(k, None)
    s.tutor_key_input = ""  # also forget a key typed but not yet saved
    s.tutor_model = T.DEFAULT_MODEL[s.tutor_provider]
    s.tutor_model_custom = ""


def _save_key() -> None:
    s = L.ss()
    key = (s.get("tutor_key_input") or "").strip()
    s.tutor_key_input = ""  # clear the field right away
    wrong = T.key_belongs_elsewhere(s.tutor_provider, key)
    if wrong:
        s.tutor_notice = (f"That looks like a {T.PROVIDERS[wrong]} key, not a {T.PROVIDERS[s.tutor_provider]} key. "
                          "It was not saved. Choose the matching provider first.")
    elif key:
        s.tutor_key = key
        s.pop("tutor_models", None)
        _load_models()  # checks the key right away and picks a model this key can use
        if s.get("tutor_models"):
            s.tutor_notice = f"Key saved for this session · {len(s.tutor_models)} model(s) available."
            _test_model()  # a one-word request proves the chosen model really works with this key


def remove_key() -> None:
    s = L.ss()
    for k in ("tutor_key", "tutor_models", "tutor_key_input", "tutor_test"):
        s.pop(k, None)
    s.tutor_notice = "Key removed."


def _load_models() -> None:
    s = L.ss()
    try:
        s.tutor_models = T.list_models(s.tutor_provider, s.tutor_key)
        if s.get("tutor_model") not in s.tutor_models:
            s.tutor_model = s.tutor_models[0]
        s.tutor_model_pick = s.tutor_model
        s.tutor_notice = f"Found {len(s.tutor_models)} model(s) for this key."
    except T.TutorError as err:
        s.tutor_notice = str(err)


def _test_model() -> None:
    """Check that the saved key can use the selected model (costs a few tokens)."""
    s = L.ss()
    model = s.get("tutor_model") or T.DEFAULT_MODEL[s.tutor_provider]
    s.tutor_panel_open = True  # keep the model panel open so the student sees the result and can switch
    start = time.monotonic()
    try:
        T.test_model(s.tutor_provider, s.get("tutor_key", ""), model)
        s.tutor_test = {"model": model, "ok": True,
                        "msg": f"{model} works with your key · replied in {time.monotonic() - start:.1f} s"}
    except T.TutorError as err:
        s.tutor_test = {"model": model, "ok": False, "msg": f"{model} is not available: {err}"}


def _on_model_pick(widget_key: str) -> None:
    s = L.ss()
    s.tutor_model_pick = s[widget_key]
    s.tutor_model = (s.get("tutor_model_custom") or "").strip() or s.tutor_model_pick
    _test_model()


def _on_model_custom() -> None:
    s = L.ss()
    s.tutor_model = (s.get("tutor_model_custom") or "").strip() or s.get("tutor_model_pick", s.tutor_model)
    _test_model()


def init_tutor_state() -> None:
    s = L.ss()
    s.setdefault("tutor_provider", "gemini")
    s.setdefault("tutor_model", T.DEFAULT_MODEL[s.tutor_provider])
    s.setdefault("tutor_msgs", [])


def ai_setup() -> None:
    """Provider, API key and model controls."""
    init_tutor_state()
    s = L.ss()
    providers = list(T.PROVIDERS)
    s.tutor_provider_sel = s.tutor_provider
    st.selectbox("AI provider", providers, key="tutor_provider_sel", format_func=T.PROVIDERS.get,
                 on_change=_on_provider_change)
    st.caption(T.KEY_HELP[s.tutor_provider])
    if s.get("tutor_key"):
        with st.container(key="row_key_saved"):
            c1, c2, c3 = st.columns([2, 1, 1], vertical_alignment="center")
            c1.success("API key saved (hidden)", icon=":material/key:")
            c2.button("Load models", key="tutor_load_models", width="stretch", icon=":material/refresh:", on_click=_load_models)
            c3.button("Remove key", key="tutor_remove_key", width="stretch", icon=":material/key_off:", on_click=remove_key)
        models = list(s.get("tutor_models") or [T.DEFAULT_MODEL[s.tutor_provider]])
        current = s.get("tutor_model_pick", s.tutor_model)
        if current not in models:
            models = [current] + models
        wkey = f"tutor_sel_{len(models)}"
        with st.container(key="row_model_pick"):
            c1, c2 = st.columns([4, 1], vertical_alignment="bottom")
            pick = c1.selectbox("Model", models, index=models.index(current), key=wkey,
                                on_change=_on_model_pick, args=(wkey,),
                                help="Changing the model runs a quick check that it works with your key")
            c2.button("Test", key="tutor_test_btn", width="stretch", icon=":material/network_check:",
                      on_click=_test_model, help="Send a one-word request to check this model works with your key")
        s.tutor_model_pick = pick
        custom = st.text_input("…or type a model id", key="tutor_model_custom", placeholder="e.g. a newer model name",
                               on_change=_on_model_custom)
        s.tutor_model = custom.strip() or pick
        test = s.get("tutor_test")
        if test and test["model"] == s.tutor_model:
            if test["ok"]:
                st.success(test["msg"], icon=":material/check_circle:")
            else:
                st.error(test["msg"], icon=":material/error:")
        else:
            st.caption(f"{s.tutor_model} has not been checked yet · press Test.")
    else:
        with st.container(key="row_key_form"):
            c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
            c1.text_input("API key", key="tutor_key_input", type="password", placeholder="Paste your API key",
                          autocomplete="off")
            c2.button("Save key", key="tutor_save_key", type="primary", width="stretch", on_click=_save_key)
    if s.get("tutor_notice"):
        st.caption(s.pop("tutor_notice"))
    ui.html_block(f'<div class="np-privacy">{ui.icon("lock")} {ui.esc(PRIVACY)}</div>')


# --------------------------------------------------------------------------- chat
def _mock_running() -> bool:
    s = L.ss()
    return s.get("stage") == "exam" and s.get("exam_mode") == "mock"


def _queue(display: str, content: str) -> None:
    L.ss().tutor_pending = (display, content)


def _clear_chat() -> None:
    L.ss().tutor_msgs = []
    L.ss().pop("tutor_ask", None)


def ask_context() -> str | None:
    """Context block for the question the student asked about (never during a running mock exam)."""
    ask = L.ss().get("tutor_ask")
    if not ask or ask["qid"] not in L.BANK or _mock_running():
        return None
    q = L.BANK[ask["qid"]]
    src = L.SOURCE_BY_KEY[q["source"]]
    return T.question_context(q, src["name"], q["source"] in L.OFFICIAL_SOURCES, ask.get("order"))


def _context_card() -> str | None:
    """The 'Asking about' card with quick follow-up buttons."""
    s = L.ss()
    ctx = ask_context()
    if not ctx:
        return None
    q = L.BANK[s.tutor_ask["qid"]]
    with st.container(border=True, key="tutor_ctx"):
        c1, c2 = st.columns([5, 1], vertical_alignment="center")
        c1.markdown(f"**Asking about:** {ui.esc(q['question'][:160])}{'…' if len(q['question']) > 160 else ''}")
        c2.button("Clear", key="tutor_ctx_clear", width="stretch", icon=":material/close:", on_click=lambda: s.pop("tutor_ask", None))
        with st.container(key="row_tutor_quick"):
            b1, b2, b3 = st.columns(3)
            for col, (label, prompt) in zip((b1, b2, b3), (
                    (":material/lightbulb: Explain this question", "Explain this question and why the correct answer is right."),
                    (":material/help: Why are the others wrong?", "Why is each of the other options wrong?"),
                    (":material/science: Give me a similar question", "Give me one similar practice question (with its answer "
                                                     "hidden until I reply)."))):
                col.button(label, key=f"tq_{label.split()[1][:8]}", width="stretch", on_click=_queue,
                           args=(prompt, f"{ctx}\n\nStudent request: {prompt}"))
    return ctx


def _system() -> str:
    return T.SYSTEM_PROMPT + ("\n\n" + T.MOCK_LOCK_NOTE if _mock_running() else "")


def _respond(display: str, content: str) -> None:
    """Send one message and stream the reply. Used by the AI Tutor page and the floating chat window."""
    s = L.ss()
    with st.chat_message("user", avatar=":material/person:"):
        st.markdown(display)
    history = [T.Message(m["role"], m["content"]) for m in s.tutor_msgs] + [T.Message("user", content)]
    with st.chat_message("assistant", avatar=":material/smart_toy:"):
        try:
            reply = st.write_stream(T.stream_reply(s.tutor_provider, s.tutor_key, s.tutor_model, _system(), history))
        except T.TutorError as err:
            st.error(str(err))
            return
    # saved only once the reply is complete, so an interrupted reply never leaves an unanswered turn behind
    s.tutor_msgs.extend([{"role": "user", "display": display, "content": content},
                         {"role": "assistant", "display": reply, "content": reply}])


def render() -> None:
    init_tutor_state()
    s = L.ss()
    ui.page_header("AI Tutor", "Your study companion for HCCDA-AI: ask questions, clarify concepts and review "
                   "practice questions.", crumb="AI Tutor", art="smart_toy")
    if _mock_running():
        st.info("A mock exam is in progress. The tutor will explain general concepts but will not discuss your "
                "exam questions until you submit.")
    if not s.get("tutor_key"):
        with st.container(border=True, key="tutor_setup"):
            st.markdown("**Connect an AI provider to start chatting.** Choose Google Gemini (free keys), OpenAI or "
                        "Anthropic Claude, and paste your own API key.")
            ai_setup()
        ui.footer()
        return

    test = s.get("tutor_test")
    checked = bool(test and test["model"] == s.tutor_model and test["ok"])
    with st.container(key="row_tutor_status"):
        c1, c2 = st.columns([4, 1], vertical_alignment="center")
        badge = "works with your key" if checked else "not checked yet"
        c1.markdown(f'<div class="np-status"><span class="dot"></span>{ui.esc(T.PROVIDERS[s.tutor_provider])} · '
                    f'<code>{ui.esc(s.tutor_model)}</code> · {badge}</div>', unsafe_allow_html=True)
        c2.button("New chat", key="tutor_clear", width="stretch", icon=":material/add_comment:", on_click=_clear_chat)
    with st.expander("Provider, key and model", icon=":material/tune:",
                     expanded=bool(s.pop("tutor_panel_open", False)) or not checked):
        ai_setup()

    _context_card()
    if s.get("tutor_prefill"):
        prefill = s.tutor_prefill
        st.button(f"Send: “{prefill[:90]}…”", key="tutor_prefill_btn", icon=":material/send:", on_click=_queue, args=(prefill, prefill))
        s.pop("tutor_prefill")

    if not s.tutor_msgs:
        ui.empty_state("forum", "Ask me anything about HCCDA-AI",
                       "For example: “Explain ModelArts and its key features” or “What does ControlNet's zero "
                       "convolution do?”")
    for m in s.tutor_msgs:
        with st.chat_message(m["role"], avatar=":material/person:" if m["role"] == "user" else ":material/smart_toy:"):
            st.markdown(m["display"])

    typed = st.chat_input("Ask anything about HCCDA-AI…", key="tutor_input")
    pending = s.pop("tutor_pending", None)
    if typed:
        _respond(typed, typed)
    elif pending:
        _respond(*pending)
    ui.footer()
