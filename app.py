"""HCCDA-AI Practice Portal by Neural ThinkPad (Streamlit UI).

Exam state and scoring live in logic.py. Styling lives in assets/style.css (+ assets/dark.css).
"""

from __future__ import annotations

import base64
import html
import time
from pathlib import Path

import streamlit as st

ASSETS = Path(__file__).parent / "assets"
LOGO = ASSETS / "logo_mark.png"  # "N" mark cropped from assets/logo.png (full logo with wordmark)

st.set_page_config(
    page_title="HCCDA-AI Practice Portal · Neural ThinkPad",
    page_icon=str(LOGO) if LOGO.exists() else "🧠",
    layout="centered",
    initial_sidebar_state="collapsed",
)

import logic as L  # noqa: E402  (st.set_page_config must run first)

APP_NAME = "HCCDA-AI Practice Portal"
COMPANY = "Neural ThinkPad"
LETTERS = "ABCDEFGHIJ"
TYPE_LABEL = {"single": "Single Answer", "multi": "Multiple Answer", "tf": "True / False"}
PROVENANCE = {"huawei": ("official", "✅ Official answers"), "portal": ("explained", "💡 With explanations"),
              "scribd": ("unofficial", "⚠️ Unofficial answers"), "teacher": ("official", "✅ Checked vs official"),
              "csdn": ("unofficial", "🌐 Translated · unofficial"),
              "guide": ("explained", "📘 Study guide · explained")}
PASS_PERCENT = 60


# --------------------------------------------------------------------------- helpers
def esc(text: str) -> str:
    return html.escape(text, quote=False)


def md_label(text: str) -> str:
    """Escape markdown control characters for button labels."""
    for ch in "\\`*_[]<>#|~$":
        text = text.replace(ch, "\\" + ch)
    return text


def html_block(markup: str) -> None:
    st.markdown(markup, unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def logo_data_uri() -> str:
    return "data:image/png;base64," + base64.b64encode(LOGO.read_bytes()).decode() if LOGO.exists() else ""


def apply_theme() -> None:
    css = (ASSETS / "style.css").read_text(encoding="utf-8")
    if L.ss().get("theme_mode") == "dark":
        css += (ASSETS / "dark.css").read_text(encoding="utf-8")
    html_block(f"<style>{css}</style>")


def top_bar() -> None:
    """Small ☀️ | 🌙 switch pinned top-right (inside the hero on the home page); brand row on exam pages."""
    if L.ss().get("theme_mode") is None:
        L.ss().theme_mode = "light"
    L.ss()._last_theme = L.ss().theme_mode
    home = L.ss().get("stage", "home") == "home"
    with st.container(key=f"theme_switch_{'home' if home else 'page'}"):  # sits inside the hero / beside the title
        st.segmented_control("Theme", ["light", "dark"], format_func={"light": "☀️", "dark": "🌙"}.get,
                             key="theme_mode", on_change=on_theme_change, label_visibility="collapsed")
    if L.ss().get("stage", "home") != "home":
        html_block(f'<div class="np-mini">{brand_mark(small=True)}<span>{APP_NAME}</span></div>')


def on_theme_change() -> None:
    s = L.ss()
    if s.theme_mode is None:  # clicking the active icon again keeps the current theme
        s.theme_mode = s.get("_last_theme", "light")


def brand_mark(small: bool = False) -> str:
    uri = logo_data_uri()
    cls = "np-logo sm" if small else "np-logo"
    if uri:
        return f'<img class="{cls}" src="{uri}" alt="{COMPANY} logo">'
    return f'<span class="{cls} txt">N</span>'


def source_badge(key: str) -> str:
    cls, label = PROVENANCE.get(key, ("unofficial", "Unofficial"))
    return f'<span class="np-badge {cls}">{label}</span>'


def footer() -> None:
    html_block(f'<div class="np-foot">© {COMPANY} · {APP_NAME}. '
               "Independent practice tool, not affiliated with Huawei.</div>")


# --------------------------------------------------------------------------- home
SHORT_NAME = {"huawei": "Huawei Exam", "portal": "Online Portal", "scribd": "Scribd Set",
              "csdn": "CSDN Bank", "teacher": "Teacher Set", "guide": "Prep Guide"}


def keep_section() -> None:
    """Clicking the active tab again would clear the selection; keep the last section instead."""
    s = L.ss()
    if s.section_pick is None:
        s.section_pick = s.get("_last_section")


def render_section(s: dict, section_ids: dict[str, list[str]]) -> None:
    ids = section_ids[s["key"]]
    counts = {t: sum(L.BANK[q]["type"] == t for q in ids) for t in L.TYPES}
    shared = [(o["name"], len(set(ids) & set(section_ids[o["key"]]))) for o in L.SOURCES if o["key"] != s["key"]]
    shared_txt = "; ".join(f"{n} with {name}" for name, n in shared if n)
    also_html = f'<div class="np-also">Shared questions: {esc(shared_txt)}</div>' if shared_txt else ""
    html_block(f"""
        <div class="np-src">
          <div class="np-src-head"><b>{esc(s['name'])}</b>{source_badge(s['key'])}</div>
          <p>{esc(s['description'])}</p>
          <div class="np-src-meta">{len(ids)} questions · {counts['single']} single ·
            {counts['multi']} multiple · {counts['tf']} true/false · Answers: {esc(s['answers'])}</div>
          {also_html}
        </div>""")
    st.button(f"Start {s['name']} ({len(ids)} questions)", key=f"start_{s['key']}", type="primary",
              width="stretch", on_click=L.start_exam, args=(s["name"], [s["key"]]))


def render_custom(sections: list[dict]) -> None:
    html_block('<div class="np-src"><div class="np-src-head"><b>🎯 Custom mix</b></div>'
               "<p>Combine any sources and question types into one exam.</p></div>")
    picked = st.multiselect("Sources", [s["key"] for s in sections], default=[s["key"] for s in sections],
                            format_func=lambda k: L.SOURCE_BY_KEY[k]["name"])
    types = st.multiselect("Question types", L.TYPES, default=L.TYPES, format_func=TYPE_LABEL.get)
    n = len(L.select_ids(picked, types))
    st.button(f"Start custom drill ({n} questions)", key="start_custom", type="primary", width="stretch",
              disabled=n == 0, on_click=L.start_exam, args=("Custom drill", picked, types))


def view_home() -> None:
    by_type = {t: len(L.select_ids(types=[t])) for t in L.TYPES}
    section_ids = {s["key"]: L.select_ids([s["key"]]) for s in L.SOURCES}
    sections = [s for s in L.SOURCES if section_ids[s["key"]]]
    html_block(f"""
        <div class="np-hero">
          <div class="np-hero-brand">{brand_mark()}<div><div class="brand">{COMPANY}</div>
            <div class="tag">Engineering Intelligent Possibilities</div></div></div>
          <h1>{APP_NAME}</h1>
          <p>Free practice for the Huawei <b>HCCDA-AI</b> certification. Instant feedback, explanations,
          a fresh shuffle on every attempt, and a final score at the end.</p>
          <div class="np-hero-stats"><span><b>{len(L.BANK)}</b> questions</span><span><b>{len(sections)}</b> sources</span>
            <span><b>{by_type['single']}</b> single</span><span><b>{by_type['multi']}</b> multiple</span>
            <span><b>{by_type['tf']}</b> true/false</span></div>
        </div>""")

    # Section bar: one tab per source (+ custom mix); the chosen one opens right below, no scrolling.
    options = [s["key"] for s in sections] + ["custom"]
    if L.ss().get("section_pick") not in options:
        L.ss().section_pick = options[0]
    with st.container(key="section_bar"):
        st.segmented_control("Choose a question source", options, key="section_pick", on_change=keep_section,
                             format_func=lambda k: "🎯 Custom mix" if k == "custom" else SHORT_NAME.get(k, k),
                             width="stretch")
    pick = L.ss().section_pick
    L.ss()._last_section = pick
    if pick == "custom":
        render_custom(sections)
    else:
        render_section(L.SOURCE_BY_KEY[pick], section_ids)

    with st.expander("How it works"):
        st.markdown(
            "- **Single answer / True-False:** tap an option. It is checked instantly.\n"
            "- **Multiple answer:** select every option you think is correct, then tap **Submit answer**. "
            "You only get the points when your selection matches exactly, as in the real exam.\n"
            "- After each answer you see the correct answer and, where available, an explanation.\n"
            "- Every question shows its **source**. Questions marked *outside exam outline* cover extra "
            "topics that are not in the official HCCDA-AI outline.\n"
            "- **Restart** gives a new order of questions *and* of options (A/B/C/D move around).\n"
            "- Your progress is private to your browser tab. Refreshing the page starts over.\n"
            "- Use the **☀️ | 🌙** switch at the top right for light or dark theme."
        )
    footer()


# --------------------------------------------------------------------------- exam
def option_row(letter: str, text: str, cls: str, tag: str = "") -> str:
    tag_html = f'<span class="tag">{tag}</span>' if tag else ""
    return f'<div class="np-opt {cls}"><span class="l">{letter}</span><span class="t">{esc(text)}</span>{tag_html}</div>'


def letters_for(orig_indices: list[int], order: list[int]) -> str:
    return ", ".join(LETTERS[order.index(i)] for i in sorted(orig_indices, key=order.index))


def explanation_block(q: dict) -> str:
    parts = []
    if q.get("explanation"):
        parts.append(f"<div>💡 {esc(q['explanation'])}</div>")
    if q.get("ref"):
        parts.append(f'<div class="ref">📚 {esc(q["ref"])}</div>')
    return f'<div class="np-expl">{"".join(parts)}</div>' if parts else ""


def render_answered(pos: int, item: dict, q: dict) -> None:
    picked, correct = set(L.ss().answers.get(pos, [])), set(q["answer"])
    rows = []
    for disp, orig in enumerate(item["order"]):
        if orig in correct and orig in picked:
            rows.append(option_row(LETTERS[disp], q["options"][orig], "ok", "Your answer ✓"))
        elif orig in picked:
            rows.append(option_row(LETTERS[disp], q["options"][orig], "bad", "Your answer ✗"))
        elif orig in correct:
            rows.append(option_row(LETTERS[disp], q["options"][orig], "miss", "Correct answer"))
        else:
            rows.append(option_row(LETTERS[disp], q["options"][orig], "dim"))
    right = letters_for(q["answer"], item["order"])
    if pos not in L.ss().answers:
        verdict = f'<div class="np-fb bad">⏭ Not answered. Correct answer: {right}</div>'
    elif L.is_correct(pos):
        verdict = f'<div class="np-fb ok">✅ Correct! +{L.q_points(q)} points<small>Answer: {right}</small></div>'
    else:
        texts = "; ".join(esc(q["options"][i]) for i in sorted(q["answer"], key=item["order"].index))
        verdict = f'<div class="np-fb bad">❌ Not quite. Correct answer: {right}<small>{texts}</small></div>'
    html_block("".join(rows) + verdict + explanation_block(q))


def render_unanswered(pos: int, item: dict, q: dict) -> None:
    run = L.ss().run
    if q["type"] == "multi":
        sel = L.ss().pending.get(pos, set())
        for disp, orig in enumerate(item["order"]):
            st.button(f"{'☑' if orig in sel else '☐'}  {LETTERS[disp]}.  {md_label(q['options'][orig])}",
                      key=f"m{int(orig in sel)}_{run}_{pos}_{orig}",  # m1_ = selected (styled in CSS)
                      width="stretch", on_click=L.toggle_multi, args=(pos, orig))
        st.button(f"Submit answer ({len(sel)} selected)", key=f"sub_{run}_{pos}", type="primary",
                  width="stretch", disabled=not sel, on_click=L.submit_multi, args=(pos,))
    else:
        for disp, orig in enumerate(item["order"]):
            label = q["options"][orig] if q["type"] == "tf" else f"{LETTERS[disp]}.  {q['options'][orig]}"
            st.button(md_label(label), key=f"s_{run}_{pos}_{orig}", width="stretch",
                      on_click=L.answer_single, args=(pos, orig))


def question_card(num: int, q: dict, hint: str = "") -> str:
    src = L.SOURCE_BY_KEY[q["source"]]["name"]
    badges = [f'<span class="np-srcchip">📌 {esc(src)}</span>']
    if q.get("outside_outline"):
        badges.append('<span class="np-flag">Outside exam outline</span>')
    if q.get("disputed"):
        badges.append('<span class="np-flag warn">Answer keys disagree</span>')
    extra = f'<div class="hint">📎 {esc(q["note"])}</div>' if q.get("note") else ""
    extra += f'<div class="hint">{hint}</div>' if hint else ""
    return (f'<div class="np-q"><div class="np-badges">{"".join(badges)}</div>'
            f'<div class="text"><span class="num">{num}.</span>{esc(q["question"])}</div>{extra}</div>')


def map_colors(widget_key: str, current: int) -> str:
    """Per-question CSS for the map: green = correct, red = wrong, blue ring = current question."""
    base = f'.st-key-{widget_key} [role="radiogroup"] > button'
    rules = []
    for p in L.ss().answers:
        kind = "ok" if L.is_correct(p) else "bad"
        rules.append(f"{base}:nth-of-type({p + 1}){{background:var(--np-{kind}) !important;"
                     f"border-color:var(--np-{kind}) !important}}"
                     f"{base}:nth-of-type({p + 1}) p{{color:#fff !important;font-weight:700}}")
    rules.append(f"{base}:nth-of-type({current + 1}){{box-shadow:0 0 0 2px var(--np-brand) !important}}")
    return f"<style>{''.join(rules)}</style>"


def view_exam() -> None:
    s = L.ss()
    total, pos = len(s.exam), s.idx
    item = s.exam[pos]
    q = L.BANK[item["qid"]]
    answered = len(s.answers)
    got, _, _ = L.score()
    html_block(f'<div class="np-top"><span class="np-chip {q["type"]}">{TYPE_LABEL[q["type"]]} · '
               f'{L.q_points(q)} pts</span><span class="np-count">Question {pos + 1} / {total} · '
               f'Answered {answered} · Score {got}</span></div>')
    st.progress(answered / total)
    html_block(question_card(pos + 1, q, "Select all correct answers, then submit." if q["type"] == "multi" else ""))

    if pos in s.answers:
        render_answered(pos, item, q)
    else:
        render_unanswered(pos, item, q)

    c1, c2 = st.columns(2)
    c1.button("← Previous", key=f"prev_{s.run}", width="stretch", disabled=pos == 0, on_click=L.goto, args=(pos - 1,))
    if pos < total - 1:
        c2.button("Next →", key=f"next_{s.run}", width="stretch", on_click=L.goto, args=(pos + 1,))
    elif answered == total:
        c2.button("See final score 🏁", key=f"fin_{s.run}", type="primary", width="stretch", on_click=L.finish)
    else:
        c2.button("Next →", key=f"next_{s.run}", width="stretch", disabled=True)
    if answered == total and pos < total - 1:
        st.button("All questions answered! See final score 🏁", key=f"fin2_{s.run}", type="primary",
                  width="stretch", on_click=L.finish)

    with st.container(border=True, key="map_panel"):
        html_block(f'<div class="np-panel-title">🗺️ Question map · {answered}/{total} answered</div>')

        def fmt(n: int) -> str:
            return f"{n} {'✓' if L.is_correct(n - 1) else '✗'}" if n - 1 in s.answers else str(n)

        st.pills("Jump to question", options=list(range(1, total + 1)), format_func=fmt,
                 key=f"jump_{s.run}", on_change=L.on_jump, label_visibility="collapsed")
        html_block(map_colors(f"jump_{s.run}", pos) +
                   '<div class="np-legend"><span class="ok"></span>Correct<span class="bad"></span>Wrong'
                   '<span class="cur"></span>Current<span></span>Not answered</div>')

    with st.container(border=True, key="options_panel"):
        html_block(f'<div class="np-panel-title">⚙️ Exam options · {esc(s.exam_title)}</div>')
        a, b, c = st.columns(3)
        a.button("🔀 Restart", key=f"rs_{s.run}", width="stretch", on_click=L.restart,
                 help="New question order and new option order")
        b.button("🏁 Finish", key=f"fn_{s.run}", width="stretch", on_click=L.finish,
                 help="Unanswered questions count as wrong")
        c.button("🏠 Home", key=f"hm_{s.run}", width="stretch", on_click=L.go_home)
    footer()


# --------------------------------------------------------------------------- results
def view_result() -> None:
    s = L.ss()
    got, total, correct = L.score()
    pct = round(100 * got / total) if total else 0
    passed = pct >= PASS_PERCENT
    elapsed = L.fmt_duration((s.finished_at or time.time()) - s.started)
    if passed:
        st.balloons()
    html_block(f"""
        <div class="np-score">
          <div class="np-ring" style="--p:{pct};--c:{'var(--np-ok)' if passed else 'var(--np-bad)'}"><div><div>
            <b>{pct}%</b><br><span>{got} / {total} pts</span></div></div></div>
          <div>
            <p class="np-verdict {'pass' if passed else 'fail'}">{'Passed 🎉' if passed else 'Keep practising 💪'}</p>
            <p class="np-kv">{esc(s.exam_title)}</p>
            <p class="np-kv">✅ Correct: <b>{correct}</b> / {len(s.exam)}</p>
            <p class="np-kv">❌ Wrong: <b>{len(s.answers) - correct}</b> · ⏭ Unanswered: <b>{len(s.exam) - len(s.answers)}</b></p>
            <p class="np-kv">⏱ Time: <b>{elapsed}</b> · Pass mark {PASS_PERCENT}%</p>
          </div>
        </div>""")

    st.markdown("#### Breakdown by type")
    for col, qtype in zip(st.columns(3), L.TYPES):
        positions = [p for p, it in enumerate(s.exam) if L.BANK[it["qid"]]["type"] == qtype]
        col.metric(TYPE_LABEL[qtype], f"{sum(map(L.is_correct, positions))}/{len(positions)}" if positions else "-")

    used = sorted({L.BANK[it["qid"]]["source"] for it in s.exam}, key=[x["key"] for x in L.SOURCES].index)
    if len(used) > 1:
        st.markdown("#### Breakdown by source")
        for col, key in zip(st.columns(len(used)), used):
            positions = [p for p, it in enumerate(s.exam) if L.BANK[it["qid"]]["source"] == key]
            col.metric(L.SOURCE_BY_KEY[key]["name"], f"{sum(map(L.is_correct, positions))}/{len(positions)}")

    a, b = st.columns(2)
    a.button("🔀 Restart", type="primary", help="New question order and new option order", width="stretch",
             on_click=L.restart)
    b.button("🏠 Home", width="stretch", on_click=L.go_home)

    wrong = [p for p in range(len(s.exam)) if not L.is_correct(p)]
    st.markdown(f"#### Review mistakes ({len(wrong)})")
    if not wrong:
        st.success("Perfect score. No mistakes to review!")
    for p in wrong:
        item = s.exam[p]
        q = L.BANK[item["qid"]]
        short = q["question"] if len(q["question"]) <= 90 else q["question"][:87] + "..."
        with st.expander(f"Q{p + 1}. {short}"):
            html_block(question_card(p + 1, q))
            render_answered(p, item, q)
    footer()


# --------------------------------------------------------------------------- router
apply_theme()
top_bar()
stage = L.ss().get("stage", "home")
if stage == "exam" and L.ss().get("exam"):
    view_exam()
elif stage == "result" and L.ss().get("exam"):
    view_result()
else:
    view_home()
