"""My Progress and Study Plan: session statistics, score trend, mastery and a study plan."""

from __future__ import annotations

import datetime as dt

import streamlit as st

import logic as L
import ui

# Official HCCDA-AI theory-exam weighting (from the exam outline).
OUTLINE = [
    ("Large Model Application – AI Painting", 25, "Diffusion models, Stable Diffusion, ControlNet, IP-Adapter, AIGC"),
    ("A Brief Introduction to AI", 24, "AI history and schools, ML vs DL, AI stages, Huawei full-stack AI"),
    ("Introduction to Huawei Cloud ModelArts", 13, "Lifecycle, ExeML, training jobs, deployment, AI Gallery"),
    ("AI Application Integration Requirement Analysis", 10, "Problem abstraction, data, functional vs non-functional"),
    ("Introduction to Large Models", 10, "Foundation models, Pangu L0/L1/L2, key technologies"),
    ("AI Application Integration Product Testing", 10, "Test data, metrics, robustness, iteration"),
    ("Huawei Cloud EI – OCR API Services", 8, "OCR scenarios and the text-recognition calling process"),
]


def go(page: str) -> None:
    L.ss().goto = page


def bars(rows: list[tuple[str, int, int]]) -> str:
    out = []
    for label, ok, n in rows:
        pct = round(100 * ok / n) if n else 0
        tone = "ok" if pct >= 70 else "mid" if pct >= ui.PASS_PERCENT else "bad"
        out.append(f'<div class="np-bar"><div class="lbl"><span>{ui.esc(label)}</span><b>{pct}%</b></div>'
                   f'<div class="trk"><div class="fill {tone}" style="width:{pct}%"></div></div>'
                   f'<small>{ok}/{n} correct</small></div>')
    return "".join(out)


def _merge(key: str) -> dict[str, list[int]]:
    total: dict[str, list[int]] = {}
    for h in L.ss().history:
        for k, (ok, n) in h[key].items():
            total.setdefault(k, [0, 0])
            total[k][0] += ok
            total[k][1] += n
    return total


def render_progress() -> None:
    s = L.ss()
    ui.page_header("My Progress", "Track your sessions, scores and mastery. (Kept for this browser session only.)",
                   crumb="My Progress", art="insights")
    hist = s.history
    if not hist:
        ui.empty_state("insights", "No finished exams yet", "Complete a practice or mock exam to see your progress here.")
        st.button("Start practising", key="pg_start", type="primary", on_click=go, args=("practice",))
        ui.footer()
        return
    attempted = sum(h["answered"] for h in hist)
    avg = round(sum(h["pct"] for h in hist) / len(hist))
    change = hist[-1]["pct"] - hist[0]["pct"] if len(hist) > 1 else 0
    ui.stat_row([
        ui.stat_card("event_available", str(len(hist)), "Practice sessions", "blue"),
        ui.stat_card("edit_square", str(attempted), "Questions attempted", "amber"),
        ui.stat_card("target", f"{avg}%", "Average score", "green"),
        ui.stat_card("trending_up", f"{change:+d}%", "Change since first session", "violet"),
    ])
    left, right = st.columns([1.6, 1], gap="large")
    with left, st.container(border=True, key="pg_trend"):
        st.markdown("**Score trend**")
        st.line_chart({"Score %": [h["pct"] for h in hist]}, height=260, y_label="Score %", x_label="Session")
    with right, st.container(border=True, key="pg_mastery"):
        st.markdown("**Mastery by source**")
        by_src = _merge("by_source")
        ui.html_block(bars([(L.SOURCE_BY_KEY[k]["name"], ok, n) for k, (ok, n) in by_src.items()]))
        st.markdown("**Mastery by question type**")
        by_type = _merge("by_type")
        ui.html_block(bars([(ui.TYPE_LABEL[k], ok, n) for k, (ok, n) in by_type.items()]))
    st.markdown("##### Recent sessions")
    rows = [{"When": dt.datetime.fromtimestamp(h["when"]).strftime("%H:%M"), "Exam": h["title"],
             "Mode": "Mock" if h["mode"] == "mock" else "Practice", "Score": f'{h["pct"]}%',
             "Correct": f'{h["correct"]}/{h["questions"]}', "Time": L.fmt_duration(h["seconds"])}
            for h in reversed(hist)]
    st.dataframe(rows, hide_index=True, width="stretch")
    ui.footer()


def ask_plan() -> None:
    s = L.ss()
    weak = _weakest()
    focus = f" My weakest area so far is {weak}." if weak else ""
    s.tutor_prefill = (f"Please make me a 7-day HCCDA-AI study plan.{focus} I have about 2 hours a day. "
                       "Follow the official exam weighting and include practice and review each day.")
    s.goto = "tutor"


def _weakest() -> str:
    by_src = {k: v for k, v in _merge("by_source").items() if v[1] >= 3}
    by_type = {k: v for k, v in _merge("by_type").items() if v[1] >= 3}
    cands = [(ok / n, L.SOURCE_BY_KEY[k]["name"]) for k, (ok, n) in by_src.items()]
    cands += [(ok / n, ui.TYPE_LABEL[k] + " questions") for k, (ok, n) in by_type.items()]
    return min(cands)[1] if cands else ""


def render_study_plan() -> None:
    s = L.ss()
    ui.page_header("Study Plan", "A plan built on the official HCCDA-AI exam weighting and your own results.",
                   crumb="Study Plan", art="event_note")
    weak = _weakest()
    tips = []
    if s.mistakes:
        tips.append(f"Revisit your **{len(s.mistakes)} mistake(s)** in the Mistake Notebook.")
    if weak:
        tips.append(f"Your weakest area so far: **{weak}**. Practise it next.")
    if not s.history:
        tips.append("Start with the **Huawei Practice Exam** (official answers) to get a baseline score.")
    tips.append("Finish each day with a short **Mock Exam** to practise under time pressure.")
    with st.container(border=True, key="plan_next"):
        st.markdown("**Your next steps**\n\n" + "\n".join(f"- {t}" for t in tips))
        with st.container(key="row_plan_actions"):
            c1, c2, c3 = st.columns(3)
            c1.button("Mistake Notebook", key="plan_mk", width="stretch", icon=":material/edit_note:", on_click=go, args=("mistakes",))
            c2.button("Take a Mock Exam", key="plan_mock", width="stretch", icon=":material/timer:", on_click=go, args=("mock",))
            c3.button("Personal plan from AI Tutor", key="plan_ai", type="primary", width="stretch",
                      icon=":material/smart_toy:",
                      on_click=ask_plan)
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("##### Exam weighting · where the points are")
        ui.html_block("".join(
            f'<div class="np-bar"><div class="lbl"><span>{ui.esc(name)}</span><b>{w}%</b></div>'
            f'<div class="trk"><div class="fill brand" style="width:{w * 4}%"></div></div><small>{ui.esc(topics)}</small></div>'
            for name, w, topics in OUTLINE))
    with right:
        st.markdown("##### 7-day plan")
        days = [
            ("Day 1", "AI fundamentals: AI/ML/DL, AI schools and stages, Huawei full-stack AI. Practise: Huawei Exam."),
            ("Day 2", "Requirement analysis: problem abstraction, data readiness, functional vs non-functional."),
            ("Day 3", "Huawei Cloud EI APIs and OCR: scenarios, calling process, AK/SK and tokens."),
            ("Day 4", "ModelArts: lifecycle, ExeML, training, deployment (real-time, batch, edge), AI Gallery."),
            ("Day 5", "Foundation models and Pangu (L0/L1/L2), plus AI painting: diffusion, Stable Diffusion, ControlNet."),
            ("Day 6", "Product testing: test data, metrics (precision, recall), robustness, error analysis, iteration."),
            ("Day 7", "Two full mock exams; review every wrong answer with the AI Tutor and the Mistake Notebook."),
        ]
        ui.html_block("".join(f'<div class="np-day"><b>{d}</b><span>{ui.esc(t)}</span></div>' for d, t in days))
    ui.footer()
