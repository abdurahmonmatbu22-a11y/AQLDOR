"""Server-side test attempt va topshiriq mantiqi.

Bu service sayt API va Telegram bot uchun umumiy bo'ladi.
Taymer faqat serverdagi `expires_at` bilan boshqariladi.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.models import (
    Question,
    Submission,
    Test,
    TestAttempt,
    TestQuestion,
    Topic,
    UserCourse,
)
from backend.db.session import SessionLocal
from backend.services.checker import (
    AnswerValidationError,
    CheckResult,
    calculate_result,
    normalize_answers,
)


class TestStateError(ValueError):
    """Test holati bilan bog‘liq xatolik."""


class TestNotOpenError(TestStateError):
    """Test hali ochilmagan."""


class TestClosedError(TestStateError):
    """Test yopilgan."""


class AttemptExpiredError(TestStateError):
    """Test vaqti tugagan."""


class AlreadySubmittedError(TestStateError):
    """Test allaqachon topshirilgan."""

    def __init__(self, submission_id: int) -> None:
        self.submission_id = submission_id
        super().__init__("Siz bu testni topshirgansiz.")


@dataclass(frozen=True)
class AttemptContext:
    attempt_id: int
    user_id: int
    test_id: int
    status: str
    started_at: datetime
    expires_at: datetime
    answers_draft: dict[str, Any]
    time_left_seconds: int


@dataclass(frozen=True)
class SubmissionResult:
    submission_id: int
    result: CheckResult
    time_spent_s: int
    submitted_at: datetime


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _attempt_context(attempt: TestAttempt, now: datetime) -> AttemptContext:
    return AttemptContext(
        attempt_id=attempt.id,
        user_id=attempt.user_id,
        test_id=attempt.test_id,
        status=attempt.status,
        started_at=attempt.started_at,
        expires_at=attempt.expires_at,
        answers_draft=dict(attempt.answers_draft or {}),
        time_left_seconds=max(0, int((attempt.expires_at - now).total_seconds())),
    )


async def _get_open_test(
    session: AsyncSession,
    test_id: int,
    now: datetime,
) -> Test:
    test = await session.scalar(
        select(Test).where(Test.id == test_id).with_for_update()
    )
    if test is None:
        raise TestStateError("Test topilmadi.")
    if not test.is_open:
        raise TestNotOpenError("Test hali ochilmagan.")
    if test.opens_at is not None and now < test.opens_at:
        raise TestNotOpenError("Test hali ochilmagan.")
    if test.closes_at is not None and now >= test.closes_at:
        raise TestClosedError("Test yopilgan.")
    return test


async def _ensure_enrolled(session: AsyncSession, user_id: int, course_id: int) -> None:
    enrolled = await session.scalar(
        select(UserCourse.user_id).where(
            UserCourse.user_id == user_id,
            UserCourse.course_id == course_id,
            UserCourse.status == "active",
        )
    )
    if enrolled is None:
        raise TestStateError("Siz bu kursga yozilmagansiz.")


async def _get_existing_submission(
    session: AsyncSession,
    user_id: int,
    test_id: int,
) -> Submission | None:
    return await session.scalar(
        select(Submission).where(
            Submission.user_id == user_id,
            Submission.test_id == test_id,
        )
    )


async def start_attempt(user_id: int, test_id: int) -> AttemptContext:
    """Testni boshlaydi yoki davom etayotgan attemptni qaytaradi."""
    now = _now()
    async with SessionLocal() as session:
        async with session.begin():
            test = await _get_open_test(session, test_id, now)
            await _ensure_enrolled(session, user_id, test.course_id)

            existing_submission = await _get_existing_submission(session, user_id, test_id)
            if existing_submission is not None:
                raise AlreadySubmittedError(existing_submission.id)

            attempt = await session.scalar(
                select(TestAttempt)
                .where(
                    TestAttempt.user_id == user_id,
                    TestAttempt.test_id == test_id,
                )
                .with_for_update()
            )
            if attempt is not None:
                if attempt.status == "submitted":
                    raise AlreadySubmittedError(0)
                if attempt.status == "expired" or attempt.expires_at <= now:
                    attempt.status = "expired"
                    raise AttemptExpiredError("Test vaqti tugagan.")
                attempt.last_seen_at = now
                return _attempt_context(attempt, now)

            expires_at = now + timedelta(minutes=test.duration_min)
            if test.closes_at is not None and test.closes_at < expires_at:
                expires_at = test.closes_at
            if expires_at <= now:
                raise TestClosedError("Test yopilgan.")

            attempt = (
                await session.execute(
                    pg_insert(TestAttempt)
                    .values(
                        user_id=user_id,
                        test_id=test_id,
                        status="in_progress",
                        answers_draft={},
                        started_at=now,
                        expires_at=expires_at,
                        last_seen_at=now,
                    )
                    .on_conflict_do_nothing()
                    .returning(TestAttempt)
                )
            ).scalar_one_or_none()

            if attempt is None:
                # Parallel so'rov attempt yaratgan bo'lsa, mavjudini qaytaramiz.
                attempt = await session.scalar(
                    select(TestAttempt)
                    .where(
                        TestAttempt.user_id == user_id,
                        TestAttempt.test_id == test_id,
                    )
                    .with_for_update()
                )
                if attempt is None:
                    raise TestStateError("Testni boshlab bo‘lmadi. Qayta urinib ko‘ring.")
                if attempt.status == "submitted":
                    raise AlreadySubmittedError(0)
                if attempt.status == "expired" or attempt.expires_at <= now:
                    attempt.status = "expired"
                    raise AttemptExpiredError("Test vaqti tugagan.")
                attempt.last_seen_at = now

            return _attempt_context(attempt, now)


async def save_draft(
    user_id: int,
    test_id: int,
    answers_draft: dict[str, str],
) -> AttemptContext:
    """Sayt testidagi vaqtinchalik javoblarni serverga saqlaydi."""
    now = _now()
    async with SessionLocal() as session:
        async with session.begin():
            attempt = await session.scalar(
                select(TestAttempt)
                .where(
                    TestAttempt.user_id == user_id,
                    TestAttempt.test_id == test_id,
                )
                .with_for_update()
            )
            if attempt is None:
                raise TestStateError("Avval testni boshlang.")
            if attempt.status == "submitted":
                raise AlreadySubmittedError(0)
            if attempt.status == "expired" or attempt.expires_at <= now:
                attempt.status = "expired"
                raise AttemptExpiredError("Test vaqti tugagan.")

            test = await _get_open_test(session, test_id, now)
            await _ensure_enrolled(session, user_id, test.course_id)

            normalized_draft: dict[str, str] = {}
            for raw_q_no, raw_answer in answers_draft.items():
                try:
                    q_no = int(raw_q_no)
                except (TypeError, ValueError) as exc:
                    raise AnswerValidationError("Savol raqami noto‘g‘ri.") from exc
                answer = str(raw_answer).upper()
                if q_no < 1 or q_no > test.total_q:
                    raise AnswerValidationError("Savol raqami test oralig‘idan tashqarida.")
                if answer not in {"A", "B", "C", "D"}:
                    raise AnswerValidationError("Faqat A, B, C, D ishlatiladi.")
                normalized_draft[str(q_no)] = answer

            attempt.answers_draft = normalized_draft
            attempt.last_seen_at = now
            return _attempt_context(attempt, now)


async def submit_attempt(
    user_id: int,
    test_id: int,
    raw_answers: str,
    *,
    source: str = "web",
) -> SubmissionResult:
    """Attemptni yakunlaydi, natijani hisoblaydi va submission yozadi."""
    now = _now()
    async with SessionLocal() as session:
        async with session.begin():
            test = await _get_open_test(session, test_id, now)
            await _ensure_enrolled(session, user_id, test.course_id)

            existing_submission = await _get_existing_submission(session, user_id, test_id)
            if existing_submission is not None:
                result = calculate_result(
                    existing_submission.answers,
                    test.answer_key,
                )
                return SubmissionResult(
                    submission_id=existing_submission.id,
                    result=result,
                    time_spent_s=existing_submission.time_spent_s or 0,
                    submitted_at=existing_submission.submitted_at,
                )

            attempt = await session.scalar(
                select(TestAttempt)
                .where(
                    TestAttempt.user_id == user_id,
                    TestAttempt.test_id == test_id,
                )
                .with_for_update()
            )
            if attempt is None:
                raise TestStateError("Avval testni boshlang.")
            if attempt.status == "submitted":
                raise AlreadySubmittedError(0)
            if attempt.status == "expired" or attempt.expires_at <= now:
                attempt.status = "expired"
                raise AttemptExpiredError("Test vaqti tugagan.")

            normalized_answers = normalize_answers(raw_answers, test.total_q)
            rows = await session.execute(
                select(
                    TestQuestion.q_no,
                    Topic.name_en,
                    Question.explanation,
                )
                .join(
                    Question,
                    (Question.test_id == TestQuestion.test_id)
                    & (Question.q_no == TestQuestion.q_no),
                )
                .outerjoin(Topic, Topic.id == TestQuestion.topic_id)
                .where(TestQuestion.test_id == test_id)
            )
            topic_by_question: dict[int, str | None] = {}
            explanation_by_question: dict[int, str | None] = {}
            for q_no, topic_name, explanation in rows:
                topic_by_question[q_no] = topic_name
                explanation_by_question[q_no] = explanation

            result = calculate_result(
                normalized_answers,
                test.answer_key,
                topic_by_question=topic_by_question,
                explanation_by_question=explanation_by_question,
            )
            time_spent_s = max(0, int((now - attempt.started_at).total_seconds()))

            submission = Submission(
                user_id=user_id,
                test_id=test_id,
                answers=result.answers,
                score=result.score,
                total_q=result.total_q,
                percent=result.percent,
                time_spent_s=time_spent_s,
                topic_results=result.topic_results,
                source=source,
                started_at=attempt.started_at,
                submitted_at=now,
            )
            session.add(submission)
            await session.flush()

            attempt.status = "submitted"
            attempt.submitted_at = now
            attempt.last_seen_at = now
            attempt.answers_draft = {}

            return SubmissionResult(
                submission_id=submission.id,
                result=result,
                time_spent_s=time_spent_s,
                submitted_at=now,
            )


async def expire_due_attempts() -> int:
    """Muddati o‘tgan attemptlarni expired holatiga o‘tkazadi."""
    now = _now()
    async with SessionLocal() as session:
        async with session.begin():
            result = await session.execute(
                update(TestAttempt)
                .where(
                    TestAttempt.status == "in_progress",
                    TestAttempt.expires_at <= now,
                )
                .values(status="expired", last_seen_at=now)
                .returning(TestAttempt.id)
            )
            return len(result.fetchall())
