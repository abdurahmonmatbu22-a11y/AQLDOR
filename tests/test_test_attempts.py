"""Server-side test attempt service testlari."""

from __future__ import annotations

import os
import uuid
from datetime import timedelta
from pathlib import Path

import psycopg
import pytest
import pytest_asyncio
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

if os.getenv("TEST_DATABASE_URL"):
    os.environ["DATABASE_URL"] = os.environ["TEST_DATABASE_URL"].replace(
        "postgresql://", "postgresql+asyncpg://"
    )

from backend.db.models import (
    Course,
    Question,
    Test as DbTest,
    TestAttempt as DbTestAttempt,
    TestQuestion as DbTestQuestion,
    User,
    UserCourse,
    UserSetting,
)
from backend.services import test_attempts as attempt_service

ROOT = Path(__file__).resolve().parents[1]
MIGRATIONS_DIR = ROOT / "db" / "migrations"

pytestmark = pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"),
    reason="TEST_DATABASE_URL berilmagan; attempt testi o'tkazib yuborildi",
)


@pytest_asyncio.fixture
async def attempt_env(monkeypatch: pytest.MonkeyPatch):
    database_url = os.environ["TEST_DATABASE_URL"]
    schema_name = f"ilmzor_attempt_{uuid.uuid4().hex}"

    with psycopg.connect(database_url, autocommit=True) as connection:
        connection.execute(f'CREATE SCHEMA "{schema_name}"')
        connection.execute(f'SET search_path TO "{schema_name}", public')
        for migration in sorted(MIGRATIONS_DIR.glob("*.sql")):
            connection.execute(migration.read_text())

    async_url = database_url.replace("postgresql://", "postgresql+asyncpg://")
    engine = create_async_engine(
        async_url,
        connect_args={"server_settings": {"search_path": f"{schema_name},public"}},
    )
    factory = async_sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr(attempt_service, "SessionLocal", factory)

    async with factory() as session:
        course_id = await session.scalar(
            select(Course.id).where(Course.slug == "ilmzor-marafon-2026")
        )
        user = User(
            telegram_id=810001,
            full_name="Test Oquvchi",
            phone="+998901234567",
            phone_normalized="+998901234567",
            grade=9,
        )
        session.add(user)
        await session.flush()
        session.add(UserSetting(user_id=user.id))
        session.add(UserCourse(user_id=user.id, course_id=course_id))

        test = DbTest(
            course_id=course_id,
            day=1,
            title="Attempt test",
            total_q=4,
            answer_key="AAAA",
            is_open=False,
            duration_min=45,
        )
        session.add(test)
        await session.flush()

        for q_no in range(1, 5):
            session.add(DbTestQuestion(test_id=test.id, q_no=q_no))
            await session.flush()
            session.add(
                Question(
                    test_id=test.id,
                    q_no=q_no,
                    question_text=f"Savol {q_no}",
                    options={"A": "1", "B": "2", "C": "3", "D": "4"},
                    correct_answer="A",
                )
            )
        test.is_open = True
        await session.commit()
        user_id = user.id
        test_id = test.id

    try:
        yield factory, user_id, test_id
    finally:
        await engine.dispose()
        with psycopg.connect(database_url, autocommit=True) as connection:
            connection.execute(f'DROP SCHEMA IF EXISTS "{schema_name}" CASCADE')


@pytest.mark.asyncio
async def test_start_resume_and_save_draft(attempt_env) -> None:
    _, user_id, test_id = attempt_env

    first = await attempt_service.start_attempt(user_id, test_id)
    second = await attempt_service.start_attempt(user_id, test_id)
    assert first.attempt_id == second.attempt_id
    assert first.status == "in_progress"
    assert first.time_left_seconds > 0

    draft = await attempt_service.save_draft(
        user_id,
        test_id,
        {"1": "A", "2": "B", "4": "D"},
    )
    assert draft.answers_draft == {"1": "A", "2": "B", "4": "D"}


@pytest.mark.asyncio
async def test_submit_and_duplicate_submission(attempt_env) -> None:
    _, user_id, test_id = attempt_env
    await attempt_service.start_attempt(user_id, test_id)

    result = await attempt_service.submit_attempt(
        user_id,
        test_id,
        "A A A A",
        source="web",
    )
    assert result.result.score == 4
    assert result.result.percent == 100
    assert result.result.wrong_questions == []

    duplicate = await attempt_service.submit_attempt(
        user_id,
        test_id,
        "A A A A",
        source="telegram",
    )
    assert duplicate.submission_id == result.submission_id


@pytest.mark.asyncio
async def test_closed_test_rejects_start(attempt_env) -> None:
    factory, user_id, test_id = attempt_env
    async with factory() as session:
        await session.execute(
            update(DbTest).where(DbTest.id == test_id).values(is_open=False)
        )
        await session.commit()

    with pytest.raises(attempt_service.TestNotOpenError):
        await attempt_service.start_attempt(user_id, test_id)


@pytest.mark.asyncio
async def test_expired_attempt_rejects_submit(attempt_env) -> None:
    factory, user_id, test_id = attempt_env
    await attempt_service.start_attempt(user_id, test_id)

    async with factory() as session:
        await session.execute(
            update(DbTestAttempt)
            .where(DbTestAttempt.user_id == user_id, DbTestAttempt.test_id == test_id)
            .values(
                started_at=attempt_service._now() - timedelta(minutes=2),
                expires_at=attempt_service._now() - timedelta(minutes=1),
            )
        )
        await session.commit()

    with pytest.raises(attempt_service.AttemptExpiredError):
        await attempt_service.submit_attempt(user_id, test_id, "AAAA")


@pytest.mark.asyncio
async def test_user_must_be_enrolled(attempt_env) -> None:
    factory, _, test_id = attempt_env
    async with factory() as session:
        user = User(telegram_id=810002, full_name="Yozilmagan Oquvchi")
        session.add(user)
        await session.commit()
        user_id = user.id

    with pytest.raises(attempt_service.TestStateError):
        await attempt_service.start_attempt(user_id, test_id)
