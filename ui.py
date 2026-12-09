"""Shared UI building blocks: theme, page header, cards and question rendering."""

from __future__ import annotations

import base64
import html
from pathlib import Path

import streamlit as st

import logic as L

ASSETS = Path(__file__).parent / "assets"
LOGO_MARK = ASSETS / "logo_mark.png"
LOGO_WIDE = ASSETS / "logo_wide.png"
APP_NAME = "HCCDA-AI Practice Portal"
COMPANY = "Neural ThinkPad"
LETTERS = "ABCDEFGHIJ"
PASS_PERCENT = 60
TYPE_LABEL = {"single": "Single Answer", "multi": "Multiple Answer", "tf": "True / False"}
SHORT_NAME = {"huawei": "Huawei Exam", "portal": "Online Portal", "scribd": "Scribd Set", "guide": "Prep Guide",
              "csdn": "CSDN Bank", "teacher": "Teacher Set", "material": "Course Material",
              "institute": "Corvit Bank"}
SOURCE_ICON = {"huawei": "verified", "portal": "language", "scribd": "description", "guide": "menu_book",
               "csdn": "translate", "teacher": "school", "material": "auto_stories", "institute": "corporate_fare",
               "all": "hub"}  # Material Symbols names
PROVENANCE = {"huawei": ("official", "Official answers"), "teacher": ("official", "Checked vs official"),
              "portal": ("explained", "With explanations"), "guide": ("explained", "Study guide"),
              "material": ("explained", "From course chapters"), "institute": ("explained", "Institute · explained"),
              "scribd": ("unofficial", "Unofficial answers"), "csdn": ("unofficial", "Translated · unofficial")}


# --------------------------------------------------------------------------- basics
def esc(text: str) -> str:
    return html.escape(str(text), quote=False)


def md_label(text: str) -> str:
    """Escape markdown control characters for button labels."""
    for ch in "\\`*_[]<>#|~$":
        text = text.replace(ch, "\\" + ch)
    return text


def html_block(markup: str) -> None:
    st.markdown(markup, unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def data_uri(path: str) -> str:
    p = Path(path)
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode() if p.exists() else ""


def icon(name: str, cls: str = "") -> str:
    """A Material Symbols (Rounded) icon by name, e.g. icon("bookmark")."""
    return f'<span class="np-ic {cls}" aria-hidden="true">{name}</span>'


def icon_html(value: str) -> str:
    """Material icon when value looks like an icon name, else the text itself."""
    return icon(value) if value.replace("_", "").isalpha() and value.islower() else esc(value)


def mark_img(cls: str = "np-logo") -> str:
    uri = data_uri(str(LOGO_MARK))
    return f'<img class="{cls}" src="{uri}" alt="{COMPANY}">' if uri else f'<span class="{cls} txt">N</span>'


# --------------------------------------------------------------------------- theme
def theme() -> str:
    return L.ss().get("theme_mode") or "light"


def apply_theme() -> None:
    css = (ASSETS / "style.css").read_text(encoding="utf-8")
    dark = (ASSETS / "dark.css").read_text(encoding="utf-8")
    if theme() == "dark":
        css += dark
    elif theme() == "system":
        css += "@media (prefers-color-scheme: dark){" + dark + "}"
    html_block(f"<style>{css}</style>")


def _keep_theme() -> None:
    s = L.ss()
    if s.get("theme_switch") is None:  # clicking the active icon again keeps the theme
        s.theme_switch = s.get("theme_mode", "light") if s.get("theme_mode") != "system" else "light"
    s.theme_mode = s.theme_switch


def _top_search() -> None:
    s = L.ss()
    query = (s.get("top_search") or "").strip()
    s.top_search = ""
    if query:
        s.bank_q = query  # the Question Bank search box picks this up
        s.goto = "bank"


def top_bar(section: str = "") -> None:
    """Tools row at the top of the page banner: portal name and section, search, AI Tutor status, light/dark switch."""
    s = L.ss()
    with st.container(key="row_topbar"):
        c1, c2, c3, c4 = st.columns([3.2, 3, 1.6, 1], vertical_alignment="center")
        crumb = f'<span class="sep">/</span><span class="sec">{esc(section)}</span>' if section else ""
        c1.markdown(f'<div class="np-topbrand">{icon("school")}<b>{APP_NAME}</b>{crumb}</div>',
                    unsafe_allow_html=True)
        c2.text_input("Search", key="top_search", placeholder="Search questions, topics…", on_change=_top_search,
                      label_visibility="collapsed", icon=":material/search:")
        tutor_on = bool(s.get("tutor_key"))
        c3.markdown(f'<div class="np-tutorstatus {"on" if tutor_on else ""}">{icon("smart_toy")}'
                    f'{"AI Tutor connected" if tutor_on else "AI Tutor offline"}</div>', unsafe_allow_html=True)
        with c4:
            theme_switch()


def page_header(title: str, subtitle: str = "", crumb: str = "", art: str = "", logo: bool = False):
    """Dark banner at the top of every page: the tools row, then the page title, subtitle and an icon or the logo.

    Returns the banner container so a page can add more inside it (e.g. buttons or the exam controls)."""
    head = st.container(key="page_head")
    with head:
        top_bar(crumb or title)
        if title:
            sub_html = f'<p class="np-sub">{esc(subtitle)}</p>' if subtitle else ""
            pic = mark_img("np-head-logo") if logo else (f'<span class="np-head-ic">{icon(art)}</span>' if art else "")
            html_block(f'<div class="np-headbody"><div class="copy"><h1 class="np-title">{esc(title)}</h1>{sub_html}'
                       f'</div>{pic}</div>')
    return head


def theme_switch() -> None:
    """The light/dark control. Call once per page run."""
    current = theme() if theme() in ("light", "dark") else "light"
    L.ss().theme_switch = current  # re-set every run: page changes recreate the widget
    with st.container(key="theme_box"):
        st.segmented_control("Theme", ["light", "dark"], key="theme_switch", on_change=_keep_theme,
                             format_func={"light": ":material/light_mode:", "dark": ":material/dark_mode:"}.get,
                             label_visibility="collapsed")


def footer() -> None:
    html_block(f'<div class="np-foot">© {COMPANY} · {APP_NAME} · Independent practice tool, not affiliated with '
               "Huawei. Your progress and AI key live only in this browser session.</div>")


# --------------------------------------------------------------------------- cards
def stat_card(icon: str, value: str, label: str, tone: str = "blue") -> str:
    return (f'<div class="np-stat"><span class="np-stat-ic {tone}">{icon_html(icon)}</span>'
            f'<div><b>{esc(value)}</b><span>{esc(label)}</span></div></div>')


def stat_row(cards: list[str]) -> None:
    html_block(f'<div class="np-stats">{"".join(cards)}</div>')


def source_badge(key: str) -> str:
    cls, label = PROVENANCE.get(key, ("unofficial", "Unofficial"))
    return f'<span class="np-badge {cls}">{esc(label)}</span>'


def empty_state(icon: str, title: str, text: str) -> None:
    html_block(f'<div class="np-empty"><div class="ic">{icon_html(icon)}</div><b>{esc(title)}</b><p>{esc(text)}</p></div>')


# --------------------------------------------------------------------------- questions
def question_card(num: int | str, q: dict, hint: str = "", font_big: bool = False) -> str:
    src = L.SOURCE_BY_KEY[q["source"]]["name"]
    chips = [f'<span class="np-chip {q["type"]}">{TYPE_LABEL[q["type"]]} · {L.q_points(q)} pts</span>',
             f'<span class="np-srcchip">{esc(src)}</span>']
    if q.get("outside_outline"):
        chips.append('<span class="np-flagchip">Outside exam outline</span>')
    if q.get("disputed"):
        chips.append('<span class="np-flagchip warn">Answer keys disagree</span>')
    extra = f'<div class="hint">{icon("attach_file")} {esc(q["note"])}</div>' if q.get("note") else ""
    extra += f'<div class="hint">{esc(hint)}</div>' if hint else ""
    big = " big" if font_big else ""
    return (f'<div class="np-q{big}"><div class="np-badges">{"".join(chips)}</div>'
            f'<div class="text"><span class="num">{num}.</span>{esc(q["question"])}</div>{extra}</div>')


def option_row(letter: str, text: str, cls: str, tag: str = "") -> str:
    tag_html = f'<span class="tag">{esc(tag)}</span>' if tag else ""
    return (f'<div class="np-opt {cls}"><span class="l">{letter}</span><span class="t">{esc(text)}</span>'
            f"{tag_html}</div>")


def letters_for(orig_indices: list[int], order: list[int]) -> str:
    return ", ".join(LETTERS[order.index(i)] for i in sorted(orig_indices, key=order.index))


def explanation_block(q: dict) -> str:
    parts = []
    if q.get("explanation"):
        parts.append(f"<div><b>Explanation:</b> {esc(q['explanation'])}</div>")
    if q.get("ref"):
        parts.append(f'<div class="ref">{icon("library_books")} {esc(q["ref"])}</div>')
    return f'<div class="np-expl">{"".join(parts)}</div>' if parts else ""


def render_revealed(picked: list[int] | None, order: list[int], q: dict, show_expl: bool = True) -> None:
    """Options with right/wrong colouring, the verdict and the explanation."""
    chosen, correct = set(picked or []), set(q["answer"])
    rows = []
    for disp, orig in enumerate(order):
        text = q["options"][orig]
        if orig in correct and orig in chosen:
            rows.append(option_row(LETTERS[disp], text, "ok", "Your answer ✓"))
        elif orig in chosen:
            rows.append(option_row(LETTERS[disp], text, "bad", "Your answer ✗"))
        elif orig in correct:
            rows.append(option_row(LETTERS[disp], text, "miss", "Correct answer"))
        else:
            rows.append(option_row(LETTERS[disp], text, "dim"))
    right = letters_for(q["answer"], order)
    if picked is None:
        verdict = f'<div class="np-fb bad">{icon("do_not_disturb_on")} Not answered. Correct answer: {right}</div>'
    elif chosen == correct:
        verdict = f'<div class="np-fb ok">{icon("check_circle")} Correct answer! +{L.q_points(q)} points</div>'
    else:
        texts = "; ".join(esc(q["options"][i]) for i in sorted(q["answer"], key=order.index))
        verdict = f'<div class="np-fb bad">{icon("cancel")} Incorrect. Correct answer: {right}<small>{texts}</small></div>'
    html_block("".join(rows) + verdict + (explanation_block(q) if show_expl else ""))


def render_choices(pos: int, item: dict, q: dict) -> None:
    """Clickable options. Mock mode keeps the current choice highlighted and editable."""
    s = L.ss()
    run = s.run
    current = set(s.answers.get(pos, []))
    if q["type"] == "multi":
        sel = s.pending.get(pos, current)
        for disp, orig in enumerate(item["order"]):
            st.button(f"{':material/check_box:' if orig in sel else ':material/check_box_outline_blank:'}  "
                      f"{LETTERS[disp]}.  {md_label(q['options'][orig])}",
                      key=f"m{int(orig in sel)}_{run}_{pos}_{orig}", width="stretch",
                      on_click=L.toggle_multi, args=(pos, orig))
        label = "Update answer" if current else "Submit answer"
        st.button(f"{label} ({len(sel)} selected)", key=f"sub_{run}_{pos}", type="primary", width="stretch",
                  disabled=not sel or sel == current, on_click=L.submit_multi, args=(pos,))
    else:
        for disp, orig in enumerate(item["order"]):
            label = q["options"][orig] if q["type"] == "tf" else f"{LETTERS[disp]}.  {q['options'][orig]}"
            # "s1_" = the option currently chosen in a mock exam (highlighted in CSS)
            st.button(md_label(label), key=f"s{int(orig in current)}_{run}_{pos}_{orig}", width="stretch",
                      on_click=L.answer_single, args=(pos, orig))


def navigator_css(widget_key: str, shown: list[int], current: int, reveal: bool) -> str:
    """Per-question colours for the navigator pills. shown = exam positions in pill order."""
    s = L.ss()
    base = f'.st-key-{widget_key} [role="radiogroup"] > button'
    rules = []
    for i, p in enumerate(shown, start=1):
        if p in s.answers:
            kind = ("ok" if L.is_correct(p) else "bad") if reveal else "ans"
            rules.append(f"{base}:nth-of-type({i}){{background:var(--np-{kind}) !important;"
                         f"border-color:var(--np-{kind}) !important}}{base}:nth-of-type({i}) p{{color:#fff !important}}")
        if p in s.get("flags", set()):
            rules.append(f"{base}:nth-of-type({i}){{box-shadow:inset 0 -4px 0 var(--np-flag) !important}}")
        if p == current:
            rules.append(f"{base}:nth-of-type({i}){{outline:2px solid var(--np-brand);outline-offset:2px}}")
    return f"<style>{''.join(rules)}</style>"
