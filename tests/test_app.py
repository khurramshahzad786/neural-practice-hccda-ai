"""Behavioural tests for the portal (Streamlit AppTest). The AI provider is faked: no network, no real key."""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import tutor as T

ROOT = Path(__file__).resolve().parent.parent
APP = str(ROOT / "app.py")
DATA = json.loads((ROOT / "questions.json").read_text(encoding="utf-8"))
BANK = {q["id"]: q for q in DATA["questions"]}
SOURCES = {s["key"]: s for s in DATA["sources"]}
SECTIONS = [k for k, s in SOURCES.items() if s["count"] or s["also_count"]]
MENU = ["dashboard", "practice", "mock", "bank", "progress", "bookmarks", "mistakes", "tutor", "revision", "plan",
        "settings"]
SECRET = "AIza-test-DO-NOT-SHOW-7f3a9c"  # Gemini-shaped fake key
REAL_LIST_MODELS = T.list_models
REAL_TEST_MODEL = T.test_model


class ModelCalls(list):
    """Recorded list_models calls; .tested holds the models checked with test_model."""


@pytest.fixture(autouse=True)
def offline_models(monkeypatch):
    """Saving a key loads the model list; keep every test offline."""
    calls = ModelCalls()

    def fake(provider, api_key):
        calls.append((provider, api_key))
        return ["model-a", "model-b"]

    monkeypatch.setattr(T, "list_models", fake)
    monkeypatch.setattr(T, "test_model", lambda provider, api_key, model: tested.append(model) or "OK")
    tested: list[str] = []
    calls.tested = tested
    return calls


def section_ids(key: str) -> list[str]:
    return sorted(q for q, v in BANK.items() if v["source"] == key or key in v["also_in"])


def app(page: str | None = None, **state) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=60)
    for k, v in state.items():
        at.session_state[k] = v
    if page:
        at.session_state["goto"] = page
    at.run()
    assert not at.exception, at.exception
    return at


def stay(at: AppTest) -> AppTest:
    """Keep the current page for the next run, as a browser does via the URL.

    AppTest re-runs its default page unless told otherwise; it has no public API for callable st.Page pages,
    so point its page hash at the page the app reported in session_state["_page"].
    """
    page = at.session_state["_page"]
    for page_hash, info in at._registered_pages.items():  # noqa: SLF001 - test-harness internals
        if info.get("url_pathname") == page:
            at._page_hash = page_hash  # noqa: SLF001
    return at


def click(at: AppTest, key: str) -> None:
    stay(at).button(key=key).click().run()
    assert not at.exception, at.exception


def rerun(at: AppTest) -> None:
    stay(at).run()
    assert not at.exception, at.exception


def start_practice(source: str = "huawei", mode: str = "practice", count: int = 0) -> AppTest:
    at = app("practice", practice_source=source)
    if mode != "practice":
        at.session_state["practice_mode"] = mode
    at.session_state["practice_count"] = count
    rerun(at)
    click(at, "start_practice")
    assert not at.exception, at.exception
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
            click(at, next(b.key for b in at.button if b.key and re.fullmatch(rf"m[01]_{s.run}_{pos}_{orig}", b.key)))
        click(at, f"sub_{s.run}_{pos}")
    else:
        orig = next(iter(right)) if correct else wrong[0]
        click(at, next(b.key for b in at.button if b.key and re.fullmatch(rf"s[01]_{s.run}_{pos}_{orig}", b.key)))
    assert not at.exception, at.exception


def goto_pos(at: AppTest, pos: int) -> None:
    at.session_state["idx"] = pos
    rerun(at)


def page_text(at: AppTest) -> str:
    parts = [m.value for m in at.markdown] + [str(e.value) for e in at.text_input] + [c.value for c in at.caption]
    parts += [e.value for e in at.success] + [e.value for e in at.error] + [e.value for e in at.info]
    parts += [b.label for b in at.button]
    return " ".join(parts).replace("&#x27;", "'").replace("&quot;", '"')


def finish(at: AppTest) -> None:
    click(at, f"fn_{at.session_state.run}")
    assert not at.exception, at.exception
    assert at.session_state.stage == "result"


# --------------------------------------------------------------------------- data
def test_bank_is_well_formed():
    for q in BANK.values():
        assert q["source"] in SOURCES and all(k in SOURCES for k in q["also_in"])
        assert q["type"] in {"single", "multi", "tf"} and q["question"].strip() and len(q["options"]) >= 2
        assert q["answer"] and all(0 <= i < len(q["options"]) for i in q["answer"])
        if q["type"] == "single":
            assert len(q["answer"]) == 1
        if q["type"] == "tf":
            assert q["options"] == ["True", "False"] and len(q["answer"]) == 1
    for key, s in SOURCES.items():
        assert s["count"] == sum(q["source"] == key for q in BANK.values())


def test_explanations_never_name_option_letters_on_shuffled_questions():
    letter_ref = re.compile(r"option\s+[A-D]\b|\b[A-D] \(|\b[A-D](, ?[A-D])+\b|\b[A-D] and [A-D]\b|answer is [A-D]\b")
    assert not [q["id"] for q in BANK.values() if q["shuffle"] and letter_ref.search(q["explanation"])]


def test_course_material_questions_name_their_chapter_and_are_not_official():
    import logic as L
    course = [q for q in BANK.values() if q["source"] == "material"]
    assert len(course) == SOURCES["material"]["count"] >= 150
    assert {q["type"] for q in course} == {"single", "multi", "tf"}
    assert all(q["ref"].startswith("Course: ") and q["explanation"].strip() for q in course)
    assert all(len(q["answer"]) < len(q["options"]) for q in course if q["type"] == "multi")
    assert "material" not in L.OFFICIAL_SOURCES


def test_corvit_questions_are_labelled_and_never_cite_the_confidential_outline():
    import logic as L
    corvit = [q for q in BANK.values() if q["source"] == "institute"]
    assert len(corvit) == SOURCES["institute"]["count"] == 70
    assert SOURCES["institute"]["name"] == "Corvit Shared Question Bank" and "institute" not in L.OFFICIAL_SOURCES
    assert all(q["ref"].startswith("Corvit AI-") and q["explanation"].strip() for q in corvit)
    quotes_outline = re.compile(r"exam outline|the outline (lists|says|states)|§", re.I)
    assert not [q["id"] for q in corvit if quotes_outline.search(q["ref"] + " " + q["explanation"])]
    assert all(len(q["answer"]) < len(q["options"]) for q in corvit if q["type"] == "multi")


def test_quick_revision_page_shows_the_cheat_sheet_and_links_to_practice():
    at = app("revision")
    text = page_text(at)
    assert "Quick Revision" in text and "Cheat sheet" in text and "ap-southeast-3" in text and "Corvit" in text
    click(at, "rev_practice")
    assert at.session_state["_page"] == "practice"


def test_official_huawei_section_totals_100_points():
    assert sum(q["points"] for q in BANK.values() if q["source"] == "huawei") == 100


# --------------------------------------------------------------------------- navigation
@pytest.mark.parametrize("page", MENU)
def test_every_menu_page_renders(page):
    at = app(page)
    assert 'class="np-title"' in page_text(at)


def test_dashboard_shows_counts_and_name():
    text = page_text(app())
    assert "Huawei HCCDA-AI" in text and str(len(BANK)) in text


# --------------------------------------------------------------------------- practice exams
@pytest.mark.parametrize("section", SECTIONS + ["all"])
def test_section_exam_has_every_question_once(section):
    at = start_practice(section)
    got = sorted(i["qid"] for i in at.session_state.exam)
    assert got == (sorted(BANK) if section == "all" else section_ids(section))


def test_exam_order_is_single_then_multi_then_true_false():
    for source in ("huawei", "all"):
        at = start_practice(source)
        rank = {"single": 0, "multi": 1, "tf": 2}
        ranks = [rank[BANK[i["qid"]]["type"]] for i in at.session_state.exam]
        assert ranks == sorted(ranks)


def test_question_count_limit_keeps_order():
    at = start_practice("all", count=20)
    exam = at.session_state.exam
    assert len(exam) == 20
    rank = {"single": 0, "multi": 1, "tf": 2}
    assert [rank[BANK[i["qid"]]["type"]] for i in exam] == sorted(rank[BANK[i["qid"]]["type"]] for i in exam)


@pytest.mark.parametrize("correct", [True, False])
def test_practice_gives_instant_feedback_and_locks(correct):
    at = start_practice()
    answer_current(at, correct)
    assert 0 in at.session_state.answers
    assert ("Correct answer!" in page_text(at)) if correct else ("Incorrect. Correct answer:" in page_text(at))
    run = at.session_state.run
    assert not any(b.key and re.match(rf"[sm][01]_{run}_0_", b.key) for b in at.button)
    assert not at.button(key=f"ask_{run}_0").disabled  # tutor available once answered


def test_navigator_colours_correct_green_and_wrong_red():
    at = start_practice()
    answer_current(at, True)
    goto_pos(at, 1)
    answer_current(at, False)
    css = page_text(at)
    assert "nth-of-type(1){background:var(--np-ok)" in css and "nth-of-type(2){background:var(--np-bad)" in css


def test_all_correct_scores_100_and_records_history():
    at = start_practice()
    n = len(at.session_state.exam)
    for pos in range(n):
        goto_pos(at, pos)
        answer_current(at, True)
    click(at, f"fin_{at.session_state.run}")
    assert at.session_state.stage == "result"
    text = page_text(at)
    assert "100%" in text and "Exam Passed" in text
    assert at.session_state.history[-1]["pct"] == 100 and not at.session_state.mistakes


def test_all_wrong_scores_zero_and_fills_mistake_notebook():
    at = start_practice()
    n = len(at.session_state.exam)
    for pos in range(n):
        goto_pos(at, pos)
        answer_current(at, False)
    finish(at)
    assert "0%" in page_text(at)
    assert len(at.session_state.mistakes) == n
    at.session_state["goto"] = "mistakes"
    at.run()
    click(at, "mk_practice")
    assert sorted(i["qid"] for i in at.session_state.exam) == sorted(at.session_state.mistakes)


def test_restart_reshuffles_questions_and_options():
    at = start_practice()
    orders = {tuple(i["qid"] for i in at.session_state.exam)}
    options = {tuple(tuple(i["order"]) for i in at.session_state.exam)}
    for _ in range(4):
        finish(at)
        click(at, "res_again")
        assert not at.exception and at.session_state.answers == {} and at.session_state.stage == "exam"
        orders.add(tuple(i["qid"] for i in at.session_state.exam))
        options.add(tuple(tuple(i["order"]) for i in at.session_state.exam))
    assert len(orders) > 1 and len(options) > 1
    for item in at.session_state.exam:
        q = BANK[item["qid"]]
        if q["type"] == "tf" or not q["shuffle"]:
            assert item["order"] == list(range(len(q["options"])))


def test_sessions_are_independent():
    a = start_practice()
    b = app()
    answer_current(a, True)
    assert b.session_state.stage == "idle" and not b.session_state.history


# --------------------------------------------------------------------------- mock exams
def test_mock_exam_uses_real_mix_and_hides_answers_until_submit():
    at = app("mock", mock_source="all")
    click(at, "start_mock")
    s = at.session_state
    types = [BANK[i["qid"]]["type"] for i in s.exam]
    assert (types.count("single"), types.count("multi"), types.count("tf")) == (12, 9, 9)
    assert s.exam_mode == "mock" and s.deadline > time.time()
    answer_current(at, False)
    text = page_text(at)
    assert "Correct answer!" not in text and "Incorrect" not in text
    assert at.button(key=f"ask_{s.run}_0").disabled  # no tutor help on exam questions during a mock
    answer_current(at, True)  # answers stay editable in a mock
    assert at.session_state.answers[0] == sorted(BANK[s.exam[0]["qid"]]["answer"])
    finish(at)
    assert "Review Answers" in page_text(at)


def test_mock_exam_auto_submits_when_time_runs_out():
    at = app("mock", mock_source="huawei")
    click(at, "start_mock")
    at.session_state["deadline"] = time.time() - 1
    rerun(at)
    rerun(at)
    assert at.session_state.stage == "result"


# --------------------------------------------------------------------------- study tools
def test_bookmarks_and_question_bank_search():
    qid = next(iter(BANK))
    at = app("bank")
    stay(at).text_input(key="bank_q").input(BANK[qid]["question"][:40]).run()
    assert f"bank_bm_{qid}" in {b.key for b in at.button}
    click(at, f"bank_bm_{qid}")
    assert qid in at.session_state.bookmarks
    at.session_state["goto"] = "bookmarks"
    at.run()
    click(at, "bm_practice")
    assert [i["qid"] for i in at.session_state.exam] == [qid]


def test_top_bar_on_every_page_and_search_opens_question_bank():
    for page in MENU:
        assert "np-topbrand" in page_text(app(page))
    at = app("dashboard")
    stay(at).text_input(key="top_search").input("ModelArts").run()
    assert at.session_state["_page"] == "bank" and at.session_state["bank_q"] == "ModelArts"
    assert any(b.key and b.key.startswith("bank_bm_") for b in at.button)


def test_theme_modes():
    assert "--np-bg:#060b16" in page_text(app(theme_mode="dark"))
    assert "prefers-color-scheme: dark" in page_text(app(theme_mode="system"))
    assert "--np-bg:#060b16" not in page_text(app(theme_mode="light"))


# --------------------------------------------------------------------------- AI tutor
@pytest.fixture
def fake_llm(monkeypatch):
    calls = []

    def fake(provider, api_key, model, system, history):
        calls.append(dict(provider=provider, key=api_key, model=model, system=system, history=list(history)))
        yield "Hello student, "
        yield "here is the explanation."

    monkeypatch.setattr(T, "stream_reply", fake)
    return calls


def save_key(at: AppTest) -> None:
    stay(at).text_input(key="tutor_key_input").input(SECRET).run()
    click(at, "tutor_save_key")
    assert at.session_state.tutor_key == SECRET


def test_api_key_is_never_rendered_and_chat_works(fake_llm):
    at = app("tutor")
    save_key(at)
    assert SECRET not in page_text(at)
    stay(at).chat_input(key="tutor_input").set_value("What is ModelArts?").run()
    assert not at.exception
    assert fake_llm and fake_llm[-1]["key"] == SECRET and fake_llm[-1]["provider"] == "gemini"
    assert T.MOCK_LOCK_NOTE not in fake_llm[-1]["system"]
    assert at.session_state.tutor_msgs[-1]["content"] == "Hello student, here is the explanation."
    assert SECRET not in page_text(at)
    at.session_state["goto"] = "settings"
    at.run()
    assert SECRET not in page_text(at)


def test_changing_provider_deletes_the_key():
    at = app("settings")
    save_key(at)
    stay(at).selectbox(key="tutor_provider_sel").set_value("openai").run()
    assert "tutor_key" not in at.session_state and at.session_state.tutor_provider == "openai"


def test_remove_and_clear_all_delete_the_key():
    at = app("tutor")
    save_key(at)
    at.session_state["goto"] = "settings"
    at.run()
    click(at, "set_clear")
    assert "tutor_key" not in at.session_state and not at.session_state.history


def test_tutor_errors_are_friendly(monkeypatch):
    def broken(*_args, **_kwargs):
        raise T.TutorError("Google Gemini rejected the API key. Check that you pasted the whole key.")
        yield  # pragma: no cover

    monkeypatch.setattr(T, "stream_reply", broken)
    at = app("tutor", tutor_key=SECRET)
    stay(at).chat_input(key="tutor_input").set_value("hi").run()
    assert not at.exception
    assert any("rejected the API key" in e.value for e in at.error)
    assert at.session_state.tutor_msgs == [] and SECRET not in page_text(at)


def test_explain_opens_the_chat_on_the_same_screen_and_history_is_kept(fake_llm):
    at = start_practice()
    answer_current(at, False)
    at.session_state["tutor_key"] = SECRET
    run = at.session_state.run
    click(at, f"ask_{run}_0")
    qid = at.session_state.exam[0]["qid"]
    assert at.session_state["_page"] == "exam" and at.session_state.tutor_dock_open  # stays on the exam
    assert BANK[qid]["question"] in fake_llm[-1]["history"][-1].content
    assert "Correct answer:" in fake_llm[-1]["history"][-1].content
    assert len(at.session_state.tutor_msgs) == 2 and SECRET not in page_text(at)
    click(at, next(b.key for b in at.button if b.key and b.key.startswith("dq_0")))  # quick follow-up
    assert len(at.session_state.tutor_msgs) == 4
    click(at, f"next_{run}")  # carry on with the exam: the chat stays open with its history
    assert at.session_state.idx == 1 and len(at.session_state.tutor_msgs) == 4
    assert "here is the explanation." in page_text(at)
    click(at, "dock_min")
    assert at.button(key="dock_fab") and len(at.session_state.tutor_msgs) == 4
    at.session_state["goto"] = "bank"
    at.run()
    click(at, "dock_fab")
    assert "here is the explanation." in page_text(at)  # history follows the student to other pages


def test_explain_from_question_bank_and_results_review(fake_llm):
    at = app("bank", tutor_key=SECRET)
    qid = next(iter(BANK))
    click(at, f"bank_ai_{qid}")
    assert at.session_state["_page"] == "bank" and BANK[qid]["question"] in fake_llm[-1]["history"][-1].content
    at = start_practice()
    answer_current(at, False)
    finish(at)
    at.session_state["tutor_key"] = SECRET
    rerun(at)
    click(at, next(b.key for b in at.button if b.key and b.key.startswith("rv_ask_")))
    qid = at.session_state.exam[at.session_state.review_pos]["qid"]
    assert at.session_state["_page"] == "results" and BANK[qid]["question"] in fake_llm[-1]["history"][-1].content


def test_explain_without_a_key_is_sent_after_connecting(fake_llm):
    at = start_practice()
    answer_current(at, True)
    click(at, f"ask_{at.session_state.run}_0")
    assert not fake_llm and at.button(key="dock_connect")
    click(at, "dock_connect")
    assert at.session_state["_page"] == "tutor"
    save_key(at)
    assert BANK[at.session_state.exam[0]["qid"]]["question"] in fake_llm[-1]["history"][-1].content
    assert SECRET not in page_text(at)


def test_chat_window_is_not_drawn_on_the_tutor_page():
    at = app("tutor")
    assert not [b for b in at.button if b.key in ("dock_fab", "dock_min")]


def test_explain_is_locked_during_a_running_mock(fake_llm):
    at = app("mock", mock_source="huawei", tutor_key=SECRET)
    click(at, "start_mock")
    at.session_state["goto"] = "bank"
    at.run()
    qid = next(iter(BANK))
    assert at.button(key=f"bank_ai_{qid}").disabled
    click(at, "dock_fab")
    assert "Mock exam in progress" in page_text(at)
    stay(at).chat_input(key="dock_input").set_value("hint for question 1?").run()
    assert T.MOCK_LOCK_NOTE in fake_llm[-1]["system"] and len(fake_llm[-1]["history"]) == 1


def test_mock_running_locks_tutor_system_prompt(fake_llm):
    at = app("mock", mock_source="huawei", tutor_key=SECRET)
    click(at, "start_mock")
    at.session_state["goto"] = "tutor"
    at.session_state["tutor_ask"] = {"qid": at.session_state.exam[0]["qid"], "order": at.session_state.exam[0]["order"]}
    at.run()
    assert "Asking about" not in page_text(at)  # no question context during a mock
    stay(at).chat_input(key="tutor_input").set_value("hint please").run()
    assert T.MOCK_LOCK_NOTE in fake_llm[-1]["system"]


def test_typed_but_unsaved_key_is_dropped_when_provider_changes():
    """Security finding F2: a key typed for one provider must never be saved/sent for another."""
    at = app("settings")
    stay(at).text_input(key="tutor_key_input").input(SECRET).run()
    stay(at).selectbox(key="tutor_provider_sel").set_value("openai").run()
    assert not at.session_state["tutor_key_input"]
    click(at, "tutor_save_key")
    assert "tutor_key" not in at.session_state


def test_key_for_another_provider_is_refused():
    at = app("settings")
    stay(at).selectbox(key="tutor_provider_sel").set_value("openai").run()
    stay(at).text_input(key="tutor_key_input").input(SECRET).run()  # a Gemini-shaped key
    click(at, "tutor_save_key")
    assert "tutor_key" not in at.session_state
    assert "looks like a Google Gemini key" in page_text(at) and SECRET not in page_text(at)


def test_mock_start_clears_earlier_tutor_context(fake_llm):
    """Security finding F1: answers discussed before a mock must not be re-sent during it."""
    at = start_practice()
    answer_current(at, False)
    at.session_state["tutor_key"] = SECRET
    click(at, f"ask_{at.session_state.run}_0")  # sent straight from the chat window
    assert any("Correct answer:" in m.content for m in fake_llm[-1]["history"])
    at.session_state["goto"] = "mock"
    at.session_state["mock_source"] = "huawei"
    at.run()
    click(at, "start_mock")
    at.session_state["goto"] = "tutor"
    at.run()
    stay(at).chat_input(key="tutor_input").set_value("which option was correct for the question we discussed?").run()
    sent = fake_llm[-1]["history"]
    assert not any("Correct answer:" in m.content for m in sent) and len(sent) == 1


def test_key_owner_detection():
    assert T.key_belongs_elsewhere("openai", "AIzaXYZ") == "gemini"
    assert T.key_belongs_elsewhere("gemini", "sk-ant-abc") == "anthropic"
    assert T.key_belongs_elsewhere("anthropic", "sk-proj-abc") == "openai"
    assert T.key_belongs_elsewhere("openai", "sk-proj-abc") is None
    assert T.key_belongs_elsewhere("gemini", "custom-format") is None


def test_list_models_requires_a_key():
    with pytest.raises(T.TutorError):
        REAL_LIST_MODELS("openai", "")


def test_best_model_prefers_stable_family():
    assert T._best_model("gemini", ["gemini-3-flash", "gemini-3-flash-preview", "gemini-3-pro"]) == "gemini-3-flash"
    assert T._best_model("openai", ["gpt-6", "gpt-6-mini", "gpt-6-nano"]) == "gpt-6-mini"
    assert T._best_model("anthropic", ["claude-opus-5-5", "claude-haiku-5-5"]) == "claude-opus-5-5"


def test_saving_a_key_loads_models_for_that_provider_only(offline_models):
    at = app("settings")
    save_key(at)
    assert offline_models == [("gemini", SECRET)] and at.session_state.tutor_models == ["model-a", "model-b"]


# --------------------------------------------------------------------------- tutor module
def test_friendly_errors_never_include_the_key():
    class AuthenticationError(Exception):
        status_code = 401

    class RateLimitError(Exception):
        status_code = 429

    for exc in (AuthenticationError(f"bad key {SECRET}"), RateLimitError(SECRET), RuntimeError(SECRET)):
        msg = str(T._friendly("openai", exc))
        assert SECRET not in msg and msg


def test_history_is_trimmed_and_starts_with_user():
    hist = [T.Message("assistant", "x")] + [T.Message("user" if i % 2 == 0 else "assistant", str(i)) for i in range(30)]
    trimmed = T._trim(hist)
    assert len(trimmed) <= T.MAX_TURNS and trimmed[0].role == "user"


def test_stream_reply_requires_a_key():
    with pytest.raises(T.TutorError):
        list(T.stream_reply("gemini", "", "m", "s", [T.Message("user", "hi")]))


# --------------------------------------------------------------------------- deploy safety
def _demo_module(tmp_path, monkeypatch, name: str, data: Path):
    import importlib

    monkeypatch.syspath_prepend(str(tmp_path))
    (tmp_path / f"{name}.py").write_text(f"import json\nITEMS = json.load(open({str(data)!r}))\n", encoding="utf-8")
    importlib.invalidate_caches()
    return importlib.import_module(name)


def test_reload_guard_reimports_once_per_process_then_only_after_a_change(tmp_path, monkeypatch):
    """Streamlit Cloud can pull new code without restarting Python, so stale modules must be re-imported.
    No .pyc files are needed: the guard compares file fingerprints it keeps for this Python process."""
    import os
    import sys

    import reload_guard

    data = tmp_path / "items.json"
    data.write_text("[1]", encoding="utf-8")
    mod = _demo_module(tmp_path, monkeypatch, "np_guard_demo", data)
    src = tmp_path / "np_guard_demo.py"
    try:
        # a process that was already running when the commit arrived cannot tell what it imported: reload once
        assert reload_guard.refresh(["np_guard_demo"]) == ["np_guard_demo"]
        assert reload_guard.refresh(["np_guard_demo"]) == []
        src.write_text("import json\nITEMS = ['new code']\n", encoding="utf-8")  # a new commit arrives
        os.utime(src, ns=(os.stat(src).st_mtime_ns + 10**9,) * 2)
        assert reload_guard.refresh(["np_guard_demo"]) == ["np_guard_demo"] and mod.ITEMS == ["new code"]
        assert reload_guard.refresh(["np_guard_demo"]) == []  # once only
    finally:
        sys.modules.pop("np_guard_demo", None)


def test_reload_guard_reimports_when_only_the_question_file_changes(tmp_path, monkeypatch):
    """A commit that changes only questions.json must still reach the bank that logic loaded at import time."""
    import sys

    import reload_guard

    data = tmp_path / "items.json"
    data.write_text("[1]", encoding="utf-8")
    mod = _demo_module(tmp_path, monkeypatch, "np_data_demo", data)
    try:
        reload_guard.refresh(["np_data_demo"], data_files=[data])
        assert reload_guard.refresh(["np_data_demo"], data_files=[data]) == []
        data.write_text("[1, 2, 3]", encoding="utf-8")  # only the data changes
        assert reload_guard.refresh(["np_data_demo"], data_files=[data]) == ["np_data_demo"] and mod.ITEMS == [1, 2, 3]
        assert reload_guard.refresh(["np_data_demo"], data_files=[data]) == []
    finally:
        sys.modules.pop("np_data_demo", None)


def test_app_watches_the_question_file_and_reloads_its_guard():
    source = Path(APP).read_text(encoding="utf-8")
    assert "importlib.reload(reload_guard)" in source and "data_files=[L.DATA_FILE]" in source



# --------------------------------------------------------------------------- model check
def test_saving_a_key_checks_the_model_and_changing_model_rechecks(offline_models):
    at = app("tutor")
    save_key(at)
    assert offline_models.tested == ["model-a"]
    assert any("model-a works with your key" in e.value for e in at.success)
    sel = next(w for w in at.selectbox if w.key and w.key.startswith("tutor_sel_"))
    stay(at)
    sel.set_value("model-b").run()
    assert offline_models.tested == ["model-a", "model-b"] and at.session_state.tutor_model == "model-b"
    click(at, "tutor_test_btn")
    assert offline_models.tested[-1] == "model-b" and SECRET not in page_text(at)


def test_unavailable_model_is_reported_without_the_key(monkeypatch):
    def refuse(provider, api_key, model):
        raise T.TutorError("This model is not available for your key.")

    monkeypatch.setattr(T, "test_model", refuse)
    at = app("tutor")
    save_key(at)
    assert any("model-a is not available" in e.value for e in at.error) and SECRET not in page_text(at)


def test_model_check_reads_only_the_first_words(monkeypatch):
    sent = []

    def fake(provider, api_key, model, system, history):
        sent.append(model)
        yield "OK"
        raise AssertionError("the check must stop after the first words")

    monkeypatch.setattr(T, "stream_reply", fake)
    assert REAL_TEST_MODEL("gemini", SECRET, "model-x") == "OK" and sent == ["model-x"]
    monkeypatch.setattr(T, "stream_reply", lambda *a: iter(["", " "]))
    with pytest.raises(T.TutorError):
        REAL_TEST_MODEL("gemini", SECRET, "model-x")
