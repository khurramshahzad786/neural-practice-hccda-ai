"""Behavioural tests for the Streamlit app using Streamlit's AppTest harness."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
APP = str(ROOT / "app.py")
DATA = json.loads((ROOT / "questions.json").read_text(encoding="utf-8"))
BANK = {q["id"]: q for q in DATA["questions"]}
SOURCES = {s["key"]: s for s in DATA["sources"]}
SECTIONS = [k for k, s in SOURCES.items() if s["count"] or s["also_count"]]


def section_ids(key: str) -> list[str]:
    """A section holds its own questions plus those that list it in also_in."""
    return sorted(q for q, v in BANK.items() if v["source"] == key or key in v["also_in"])


def new_app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=60)
    at.run()
    assert not at.exception
    return at


def start(at: AppTest, key: str = "start_huawei") -> AppTest:
    section = key.removeprefix("start_")
    if section != "huawei":  # open that tab in the section bar first
        at.session_state["section_pick"] = section
        at.run()
    at.button(key=key).click().run()
    assert not at.exception
    assert at.session_state.stage == "exam"
    return at


def answer_current(at: AppTest, correct: bool) -> None:
    s = at.session_state
    pos = s.idx
    q = BANK[s.exam[pos]["qid"]]
    right = set(q["answer"])
    wrong = [i for i in range(len(q["options"])) if i not in right]
    if q["type"] == "multi":
        for orig in (right if correct else {wrong[0]}):
            at.button(key=f"m0_{s.run}_{pos}_{orig}").click().run()
        at.button(key=f"sub_{s.run}_{pos}").click().run()
    else:
        orig = next(iter(right)) if correct else wrong[0]
        at.button(key=f"s_{s.run}_{pos}_{orig}").click().run()
    assert not at.exception


def page_html(at: AppTest) -> str:
    return " ".join(m.value for m in at.markdown)


def test_bank_is_well_formed():
    assert BANK
    for q in BANK.values():
        assert q["source"] in SOURCES and all(k in SOURCES for k in q["also_in"])
        assert q["type"] in {"single", "multi", "tf"}
        assert q["question"].strip() and len(q["options"]) >= 2
        assert q["answer"] and all(0 <= i < len(q["options"]) for i in q["answer"])
        assert isinstance(q["explanation"], str) and isinstance(q["ref"], str)
        if q["type"] == "single":
            assert len(q["answer"]) == 1
        if q["type"] == "tf":
            assert q["options"] == ["True", "False"] and len(q["answer"]) == 1
    for key, s in SOURCES.items():
        assert s["count"] == sum(q["source"] == key for q in BANK.values())


def test_explanations_never_name_option_letters_on_shuffled_questions():
    """Options are reshuffled every attempt, so 'answer B' or 'A, C' in an explanation would be wrong."""
    import re

    letter_ref = re.compile(r"option\s+[A-D]\b|\b[A-D] \(|\b[A-D](, ?[A-D])+\b|\b[A-D] and [A-D]\b|answer is [A-D]\b")
    bad = [q["id"] for q in BANK.values() if q["shuffle"] and letter_ref.search(q["explanation"])]
    assert not bad, bad


def test_official_huawei_section_totals_100_points():
    assert sum(q["points"] for q in BANK.values() if q["source"] == "huawei") == 100


def test_home_section_bar_opens_each_section_below_it():
    at = new_app()
    assert "HCCDA-AI Practice Portal" in page_html(at)
    assert at.session_state["section_pick"] == SECTIONS[0]
    for key in SECTIONS + ["custom"]:
        at.session_state["section_pick"] = key
        at.run()
        assert not at.exception
        assert {b.key for b in at.button if b.key and b.key.startswith("start_")} == {f"start_{key}"}


@pytest.mark.parametrize("section", SECTIONS)
def test_section_exam_has_every_question_of_that_source_once(section):
    at = start(new_app(), f"start_{section}")
    got = sorted(i["qid"] for i in at.session_state.exam)
    assert got == section_ids(section)


def test_teacher_section_has_its_30_questions_with_official_answers():
    ids = section_ids("teacher")
    assert len(ids) == 30
    assert all(BANK[q]["source"] == "huawei" for q in ids)


@pytest.mark.parametrize("key", ["start_huawei", "start_custom"])
def test_exam_order_is_single_then_multi_then_true_false(key):
    at = start(new_app(), key)
    types = [BANK[i["qid"]]["type"] for i in at.session_state.exam]
    rank = {"single": 0, "multi": 1, "tf": 2}
    assert [rank[t] for t in types] == sorted(rank[t] for t in types)


def test_restart_reshuffles_questions_and_options():
    at = start(new_app())
    orders = {tuple(i["qid"] for i in at.session_state.exam)}
    option_orders = {tuple(tuple(i["order"]) for i in at.session_state.exam)}
    for _ in range(4):
        at.button(key=f"rs_{at.session_state.run}").click().run()
        assert not at.exception and at.session_state.answers == {}
        orders.add(tuple(i["qid"] for i in at.session_state.exam))
        option_orders.add(tuple(tuple(i["order"]) for i in at.session_state.exam))
    assert len(orders) > 1 and len(option_orders) > 1
    for item in at.session_state.exam:
        q = BANK[item["qid"]]
        if q["type"] == "tf" or not q["shuffle"]:
            assert item["order"] == list(range(len(q["options"])))
        assert sorted(item["order"]) == list(range(len(q["options"])))


@pytest.mark.parametrize("correct", [True, False])
def test_instant_feedback_and_lock(correct):
    at = start(new_app())
    answer_current(at, correct)
    s = at.session_state
    assert 0 in s.answers
    assert ("Correct!" in page_html(at)) if correct else ("Correct answer:" in page_html(at))
    assert not any(b.key and b.key.startswith((f"s_{s.run}_0_", f"m0_{s.run}_0_")) for b in at.button)


def test_explanation_and_source_are_shown_after_answering():
    at = start(new_app(), "start_portal")
    q = BANK[at.session_state.exam[0]["qid"]]
    assert "Online Practice Portal" in page_html(at)
    answer_current(at, correct=False)
    assert q["explanation"][:30] in page_html(at).replace("&#x27;", "'").replace("&quot;", '"')


def test_full_exam_all_correct_scores_100():
    at = start(new_app())
    n = len(at.session_state.exam)
    for pos in range(n):
        at.session_state.idx = pos
        at.run()
        answer_current(at, correct=True)
    at.session_state.idx = n - 1
    at.run()
    at.button(key=f"fin_{at.session_state.run}").click().run()
    assert at.session_state.stage == "result"
    assert "100%" in page_html(at) and "Passed" in page_html(at)


def test_all_wrong_scores_zero_and_fails():
    at = start(new_app())
    for pos in range(len(at.session_state.exam)):
        at.session_state.idx = pos
        at.run()
        answer_current(at, correct=False)
    at.button(key=f"fn_{at.session_state.run}").click().run()
    assert "0%" in page_html(at) and "Keep practising" in page_html(at)


def test_sessions_are_independent():
    a = start(new_app())
    b = new_app()
    answer_current(a, correct=True)
    assert b.session_state.get("stage", "home") == "home" and "answers" not in b.session_state


def test_custom_drill_filters_by_type():
    at = new_app()
    at.session_state["section_pick"] = "custom"
    at.run()
    at.multiselect[1].set_value(["multi"]).run()
    at = start(at, "start_custom")
    assert {BANK[i["qid"]]["type"] for i in at.session_state.exam} == {"multi"}


def test_sun_moon_switch_changes_theme():
    at = new_app()
    assert at.session_state["theme_mode"] == "light"
    at.session_state["theme_mode"] = "dark"
    at.run()
    assert not at.exception and "--np-bg:#060a14" in page_html(at)
    at.session_state["theme_mode"] = "light"
    at.run()
    assert "--np-bg:#060a14" not in page_html(at)


def test_csdn_section_is_loaded():
    assert SOURCES["csdn"]["count"] >= 40


def test_question_map_colours_correct_green_and_wrong_red():
    at = start(new_app())
    answer_current(at, correct=True)
    at.session_state.idx = 1
    at.run()
    answer_current(at, correct=False)
    css = page_html(at)
    assert "nth-of-type(1){background:var(--np-ok)" in css
    assert "nth-of-type(2){background:var(--np-bad)" in css
    assert not any(e.type == "expander" for e in at.main)  # panels are always open
