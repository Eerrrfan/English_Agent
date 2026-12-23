
import pytest

from policy import (
    SKILL_PLAN,
    question_for,
    adjust_level,
    clean_evidence,
    summarize
)


def test_fixed_five_question_plan():
    assert SKILL_PLAN == [
        "writing",
        "extended_writing",
        "grammar",
        "vocabulary",
        "reading"
    ]


def test_all_five_questions():
    for number in range(1, 6):
        question = question_for(number, "B1")

        assert question["number"] == number
        assert question["level"] == "B1"
        assert question["text"]


def test_reading_has_passage():
    question = question_for(5, "B1")

    assert question["skill"] == "reading"
    assert question["passage"]

    for part in range(1, 5):
        assert f"({part})" in question["text"]

def test_invalid_question_number():
    with pytest.raises(ValueError):
        question_for(6, "B1")


def test_adaptive_level():
    assert adjust_level("B1", 4.5) == "B2"
    assert adjust_level("B1", 1.5) == "A2"
    assert adjust_level("B1", 3.0) == "B1"


def test_short_answer_is_unusable():
    result = clean_evidence(
        {
            "usable": True,
            "evidence": [],
            "errors": [],
            "reading": None
        },
        "Hi",
        {"skill": "writing"}
    )

    assert result["usable"] is False


def test_empty_summary():
    result = summarize([])

    assert result["level"] == "Insufficient Evidence"
    assert result["confidence"] == "Low"
