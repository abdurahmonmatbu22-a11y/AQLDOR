"""Test javoblarini tekshirish uchun umumiy service.

Bot va sayt API shu moduldan foydalanadi. Shu sababli ball hisoblash
mantig‘i ikki joyda takrorlanmaydi.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

_ALLOWED_ANSWERS = frozenset({"A", "B", "C", "D"})
_SEPARATORS = re.compile(r"[\s,\.]+")


class AnswerValidationError(ValueError):
    """Javoblar formati noto‘g‘ri."""


class AnswerCountError(AnswerValidationError):
    """Javoblar soni testdagi savollar soniga mos emas."""

    def __init__(self, received: int, expected: int) -> None:
        self.received = received
        self.expected = expected
        if received < expected:
            message = (
                f"Siz {received} ta javob yubordingiz. "
                f"Yana {expected - received} ta kerak."
            )
        else:
            message = (
                f"Siz {received} ta javob yubordingiz. "
                f"Faqat {expected} ta javob kerak."
            )
        super().__init__(message)


class InvalidAnswerError(AnswerValidationError):
    """A/B/C/D dan boshqa harf topildi."""

    def __init__(self, question_no: int, value: str) -> None:
        self.question_no = question_no
        self.value = value
        super().__init__(
            "Faqat A, B, C, D ishlatiladi. "
            f"Xato: {question_no}-savolda «{value}»."
        )


@dataclass(frozen=True)
class WrongQuestion:
    q_no: int
    given_answer: str
    correct_answer: str
    topic: str | None = None
    explanation: str | None = None


@dataclass(frozen=True)
class CheckResult:
    answers: str
    answer_key: str
    score: int
    total_q: int
    percent: Decimal
    topic_results: dict[str, dict[str, int]] = field(default_factory=dict)
    wrong_questions: list[WrongQuestion] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "answers": self.answers,
            "score": self.score,
            "total_q": self.total_q,
            "percent": str(self.percent),
            "topic_results": self.topic_results,
            "wrong_questions": [
                {
                    "q_no": item.q_no,
                    "given_answer": item.given_answer,
                    "correct_answer": item.correct_answer,
                    "topic": item.topic,
                    "explanation": item.explanation,
                }
                for item in self.wrong_questions
            ],
        }


def normalize_answers(raw: str, total_q: int) -> str:
    """Javoblarni tozalaydi va tekshiradi.

    Qabul qilinadi: `ABCDA`, `A B C D A`, `A,B,C,D,A`, `a b c d a`.
    Bo'sh joy, vergul va nuqta olib tashlanadi.
    """
    if total_q <= 0:
        raise ValueError("Test savollar soni 0 dan katta bo'lishi kerak.")

    cleaned = _SEPARATORS.sub("", raw).upper()
    for index, value in enumerate(cleaned, start=1):
        if value not in _ALLOWED_ANSWERS:
            raise InvalidAnswerError(index, value)

    if len(cleaned) != total_q:
        raise AnswerCountError(len(cleaned), total_q)
    return cleaned


def calculate_result(
    answers: str,
    answer_key: str,
    *,
    topic_by_question: dict[int, str | int | None] | None = None,
    explanation_by_question: dict[int, str | None] | None = None,
) -> CheckResult:
    """Normalize qilingan javoblar va kalit bo‘yicha natijani hisoblaydi."""
    if not answer_key:
        raise ValueError("Test kaliti bo'sh bo'lmasligi kerak.")
    if len(answers) != len(answer_key):
        raise AnswerCountError(len(answers), len(answer_key))

    normalized_answers = normalize_answers(answers, len(answer_key))
    normalized_key = answer_key.upper()
    if any(value not in _ALLOWED_ANSWERS for value in normalized_key):
        raise ValueError("Test kaliti faqat A, B, C, D harflaridan iborat bo'lishi kerak.")

    topic_by_question = topic_by_question or {}
    explanation_by_question = explanation_by_question or {}
    topic_results: dict[str, dict[str, int]] = {}
    wrong_questions: list[WrongQuestion] = []
    score = 0

    for index, (given, correct) in enumerate(
        zip(normalized_answers, normalized_key, strict=True),
        start=1,
    ):
        raw_topic = topic_by_question.get(index)
        topic = str(raw_topic) if raw_topic not in (None, "") else None
        is_correct = given == correct

        if topic is not None:
            stats = topic_results.setdefault(
                topic, {"total": 0, "correct": 0, "wrong": 0}
            )
            stats["total"] += 1
            if is_correct:
                stats["correct"] += 1
            else:
                stats["wrong"] += 1

        if is_correct:
            score += 1
        else:
            wrong_questions.append(
                WrongQuestion(
                    q_no=index,
                    given_answer=given,
                    correct_answer=correct,
                    topic=topic,
                    explanation=explanation_by_question.get(index),
                )
            )

    total_q = len(normalized_key)
    percent = (
        Decimal(score) * Decimal(100) / Decimal(total_q)
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    return CheckResult(
        answers=normalized_answers,
        answer_key=normalized_key,
        score=score,
        total_q=total_q,
        percent=percent,
        topic_results=topic_results,
        wrong_questions=wrong_questions,
    )
