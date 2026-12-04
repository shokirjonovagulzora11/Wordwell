"""Tests for the mock API logic. Run from the repo root:  python -m pytest -q"""
import pytest

from backend.mock_store import ApiError, MockStore, answers_match, reading_view, READINGS


@pytest.fixture
def s():
    return MockStore()


def test_apostrophe_forms_are_accepted():
    assert answers_match("o'rganmoq", "o‘rganmoq")
    assert answers_match("Ta'sir", "ta’sir")
    assert answers_match("muhim", "juda muhim")


def test_empty_answer_key_never_matches():
    assert not answers_match("anything", "")
    assert not answers_match("", "muhim")


def test_word_forms_are_highlighted():
    r = next(x for x in READINGS if x["id"] == "r_102")
    v = reading_view(r, ["maintain"])
    texts = {r["paragraphs"][sp["paragraph"]][sp["start"]:sp["end"]] for sp in v["spans"]}
    assert "Maintaining" in texts and "maintain" in texts


def test_two_students_get_different_focus_words(s):
    a = s.topics("u_aziza", "homework")["focus_words"]
    j = s.topics("u_javohir", "homework")["focus_words"]
    assert a != j


def test_full_loop_rotates_one_recalled_word(s):
    out = s.start_plan("u_aziza", "homework", "Psychology")
    plan, reading = out["plan"], out["reading"]
    assert plan["article_number"] == 1 and reading["spans"]
    for n in range(3):
        res = s.finish("u_aziza", reading["id"], plan["id"], "good")
        plan, reading = res["plan"], res["next_reading"]
    assert plan["status"] == "quiz_ready" and reading is None
    assert s.current_plan("u_aziza")["plan"]["status"] == "quiz_ready"   # survives a reload

    quiz = s.build_quiz("u_aziza", plan["id"])
    kinds = {i["lemma"]: i["kind"] for i in quiz["items"]}
    assert kinds["maintain"] == "recognition"        # learning → multiple choice
    assert kinds["significant"] == "recall"          # recognized → typed
    assert kinds.get("influence") == "delayed"       # due delayed check
    answers = {"maintain": "saqlamoq", "significant": "muhim", "approach": "wrong", "influence": "ta'sir"}
    for it in quiz["items"]:
        s.answer("u_aziza", it["id"], answers[it["lemma"]])
    done = s.complete("u_aziza", quiz["quiz_id"])
    assert done["replaced"] == {"from": "significant", "to": "influence"}
    assert done["plan"]["article_number"] == 1 and done["next_reading"]
    words = {w["lemma"]: w for w in s.my_words("u_aziza")["words"]}
    assert words["maintain"]["status"] == "recognized"
    assert words["significant"]["status"] == "recalled" and words["significant"]["next_check_at"]
    assert words["approach"]["status"] == "recognized"   # wrong answer → one stage back


def test_finish_rejects_wrong_reading(s):
    out = s.start_plan("u_aziza", "homework", "Psychology")
    with pytest.raises(ApiError):
        s.finish("u_aziza", "r_999", out["plan"]["id"], None)


def test_delayed_checks_lead_to_mastery(s):
    w = s.words["u_aziza"]["explore"]                 # recalled personal word
    for _ in range(3):
        s.time_travel(30)
        s.plans["u_aziza"] = {"id": "p_x", "mode": "personal", "topic": "Psychology",
                              "focus_words": ["curiosity", "improve", "focus"], "cycle": 0,
                              "article_number": 3, "status": "quiz_ready", "current_reading": "r_101"}
        w["next_check_at"] = w["next_check_at"] or s.words["u_aziza"]["influence"]["next_check_at"]
        quiz = s.build_quiz("u_aziza", "p_x")
        for it in quiz["items"]:
            if it["lemma"] == "explore":
                s.answer("u_aziza", it["id"], "o'rganmoq")
    assert w["status"] == "mastered"


def test_teacher_privacy_and_assignment(s):
    s.add_word("u_aziza", "serendipity")
    detail = s.student_detail("u_teacher", "c_b1_4", "u_aziza")
    lemmas = {w["lemma"] for w in detail["words"]}
    assert "serendipity" not in lemmas and "curiosity" not in lemmas
    res = s.assign_words("u_teacher", "c_b1_4", "mitigate, maintain")
    assert res == {"added": ["mitigate"], "already": ["maintain"]}
    assert s.words["u_javohir"]["mitigate"]["status"] == "learning"
    with pytest.raises(ApiError):
        s.class_students("u_aziza", "c_b1_4")          # students cannot open teacher endpoints


def test_reset_restores_teacher_words(s):
    s.assign_words("u_teacher", "c_b1_4", "mitigate")
    s.reset()
    assert "mitigate" not in s.teacher_words
