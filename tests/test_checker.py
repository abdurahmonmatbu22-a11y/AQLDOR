"""Umumiy checker service testlari."""

from __future__ import annotations

from decimal import Decimal

import pytest

from backend.services.checker import (
    AnswerCountError,
    InvalidAnswerError,
    calculate_result,
    normalize_answers,
)


@pytest.mark.parametrize(
    "raw",
    ["ABCDA", "A B C D A", "A,B,C,D,A", "A. B. C. D. A.", "a b c d a"],
)
def test_normalize_answers_accepts_common_formats(raw: str) -> None:
    assert normalize_answers(raw, 5) == "ABCDA"


def test_normalize_answers_reports_missing_count() -> None:
    with pytest.raises(AnswerCountError) as exc_info:
        normalize_answers("A B C", 5)
    assert exc_info.value.received == 3
    assert exc_info.value.expected == 5
    assert "Yana 2 ta kerak" in str(exc_info.value)


def test_normalize_answers_reports_extra_count() -> None:
    with pytest.raises(AnswerCountError) as exc_info:
        normalize_answers("A B C D A A", 5)
    assert exc_info.value.received == 6


def test_normalize_answers_reports_invalid_question_number() -> None:
    with pytest.raises(InvalidAnswerError) as exc_info:
        normalize_answers("A B C E A", 5)
    assert exc_info.value.question_no == 4
    assert exc_info.value.value == "E"
    assert "4-savolda" in str(exc_info.value)


def test_calculate_result_score_percent_and_topics() -> None:
    result = calculate_result(
        "ABCDA",
        "ABCDB",
        topic_by_question={1: "Algebra", 2: "Algebra", 3: "Geometry", 4: "Geometry", 5: "Algebra"},
        explanation_by_question={5: "To‘g‘ri javob B"},
    )

    assert result.score == 4
    assert result.total_q == 5
    assert result.percent == Decimal("80.00")
    assert result.topic_results["Algebra"] == {"total": 3, "correct": 2, "wrong": 1}
    assert result.topic_results["Geometry"] == {"total": 2, "correct": 2, "wrong": 0}
    assert len(result.wrong_questions) == 1
    assert result.wrong_questions[0].q_no == 5
    assert result.wrong_questions[0].explanation == "To‘g‘ri javob B"


def test_calculate_result_all_correct() -> None:
    result = calculate_result("A" * 44, "A" * 44)
    assert result.score == 44
    assert result.percent == Decimal("100.00")
    assert result.wrong_questions == []


def test_calculate_result_all_wrong() -> None:
    result = calculate_result("A" * 44, "B" * 44)
    assert result.score == 0
    assert result.percent == Decimal("0.00")
    assert len(result.wrong_questions) == 44


def test_calculate_result_rounds_percent() -> None:
    result = calculate_result("A" * 27 + "B" * 17, "A" * 44)
    assert result.score == 27
    assert result.percent == Decimal("61.36")


def test_check_result_to_dict_is_json_friendly() -> None:
    result = calculate_result("AB", "AA")
    data = result.to_dict()
    assert data["score"] == 1
    assert data["percent"] == "50.00"
    assert data["wrong_questions"][0]["q_no"] == 2
