"""Behavioural tests for the Streamlit app using Streamlit's AppTest harness."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
APP = str(ROOT / "app.py")
BANK = {q["id"]: q for q in json.loads((ROOT / "questions.json").read_text(encoding="utf-8"))["questions"]}


def new_app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    assert not at.exception
    return at


def start(at: AppTest, label_prefix: str = "Start practice exam") -> AppTest:
    btn = next(b for b in at.button if b.label.startswith(label_prefix))
    btn.click().run()
    assert not at.exception
    assert at.session_state.stage == "exam"
    return at


def answer_current(at: AppTest, correct: bool) -> None:
    s = at.session_state
    pos = s.idx
    item = s.exam[pos]
    q = BANK[item["qid"]]
    right = set(q["answer"])
    wrong = [i for i in range(len(q["options"])) if i not in right]
    if q["type"] == "multi":
        picks = right if correct else {wrong[0]}
        for orig in picks:
            at.button(key=f"m0_{s.run}_{pos}_{orig}").click().run()
        at.button(key=f"sub_{s.run}_{pos}").click().run()
    else:
        orig = next(iter(right)) if correct else wrong[0]
        at.button(key=f"s_{s.run}_{pos}_{orig}").click().run()
    assert not at.exception


def test_bank_is_well_formed():
    assert BANK
    for q in BANK.values():
        assert q["type"] in {"single", "multi", "tf"}
        assert q["question"].strip()
        assert len(q["options"]) >= 2
        assert q["answer"] and all(0 <= i < len(q["options"]) for i in q["answer"])
        if q["type"] == "single":
            assert len(q["answer"]) == 1
        if q["type"] == "tf":
            assert q["options"] == ["True", "False"] and len(q["answer"]) == 1


def test_home_renders():
    at = new_app()
    assert any(b.label.startswith("Start practice exam") for b in at.button)


def test_full_exam_has_every_question_and_reshuffles_on_restart():
    at = start(new_app())
    exam = at.session_state.exam
    assert sorted(i["qid"] for i in exam) == sorted(BANK), "every question must appear exactly once"

    orders = {tuple(i["qid"] for i in exam)}
    option_orders = {tuple(tuple(i["order"]) for i in exam)}
    for _ in range(4):
        at.session_state.stage = "exam"
        at.button(key=f"rs_{at.session_state.run}").click().run()
        assert not at.exception
        assert at.session_state.answers == {}
        orders.add(tuple(i["qid"] for i in at.session_state.exam))
        option_orders.add(tuple(tuple(i["order"]) for i in at.session_state.exam))
    assert len(orders) > 1, "question order should change on restart"
    assert len(option_orders) > 1, "option order should change on restart"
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
    html = " ".join(m.value for m in at.markdown)
    assert ("Correct!" in html) if correct else ("Correct answer:" in html)
    # answered question shows no answer buttons any more (locked)
    assert not any(b.key and b.key.startswith((f"s_{s.run}_0_", f"m0_{s.run}_0_")) for b in at.button)


def test_full_exam_all_correct_scores_100():
    at = start(new_app())
    n = len(at.session_state.exam)
    for pos in range(n):
        at.session_state.idx = pos
        at.run()
        answer_current(at, correct=True)
    assert len(at.session_state.answers) == n
    at.session_state.idx = n - 1
    at.run()
    at.button(key=f"fin_{at.session_state.run}").click().run()
    assert not at.exception
    assert at.session_state.stage == "result"
    page = " ".join(m.value for m in at.markdown)
    assert "100%" in page and "Passed" in page


def test_all_wrong_scores_zero_and_fails():
    at = start(new_app())
    n = len(at.session_state.exam)
    for pos in range(n):
        at.session_state.idx = pos
        at.run()
        answer_current(at, correct=False)
    at.button(key=f"fn_{at.session_state.run}").click().run()
    page = " ".join(m.value for m in at.markdown)
    assert "0%" in page and "Keep practising" in page


def test_sessions_are_independent():
    a = start(new_app())
    b = new_app()
    answer_current(a, correct=True)
    assert b.session_state.get("stage", "home") == "home"
    assert "answers" not in b.session_state


def test_drill_by_type_uses_only_selected_types():
    at = new_app()
    at.multiselect[0].set_value(["multi"]).run()
    at = start(at, "Start drill")
    assert at.session_state.exam
    assert {BANK[i["qid"]]["type"] for i in at.session_state.exam} == {"multi"}
