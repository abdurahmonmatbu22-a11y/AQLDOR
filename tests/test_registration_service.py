"""Ro'yxatdan o'tish service'ini haiqiy PostgreSQL ustida tekshiradi."""

from __future__ import annotations

import os
import uuid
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

from bot.services import registration as registration_service
from backend.db.models import User, UserFsmState
from bot.states import RegistrationStatus, RegistrationStep

ROOT = Path(__file__).resolve().parents[1]
MIGRATIONS_DIR = ROOT / "db" / "migrations"

pytestmark = pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"),
    reason="TEST_DATABASE_URL berilmagan; service integratsion testi o'tkazib yuborildi",
)


@pytest_asyncio.fixture
async def session_factory(monkeypatch: pytest.MonkeyPatch):
    database_url = os.environ["TEST_DATABASE_URL"]
    schema_name = f"ilmzor_reg_{uuid.uuid4().hex}"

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
    monkeypatch.setattr(registration_service, "SessionLocal", factory)

    try:
        yield factory
    finally:
        await engine.dispose()
        with psycopg.connect(database_url, autocommit=True) as connection:
            connection.execute(f'DROP SCHEMA IF EXISTS "{schema_name}" CASCADE')


@pytest.mark.asyncio
async def test_full_registration_flow(session_factory) -> None:
    telegram_id = 800001

    context = await registration_service.start_or_resume_registration(
        telegram_id, "Sardor Ormonov"
    )
    assert context.status == RegistrationStatus.STARTED
    assert context.step == RegistrationStep.NAME

    state = await registration_service.save_full_name(context.user_id, "Sardor O‘rmonov")
    assert state.step == RegistrationStep.PHONE
    assert state.data["full_name"] == "Sardor O‘rmonov"

    state = await registration_service.save_phone(context.user_id, "+998 90 123 45 67")
    assert state.step == RegistrationStep.GRADE
    assert state.data["phone"] == "+998901234567"

    state = await registration_service.save_grade(context.user_id, 9)
    assert state.step == RegistrationStep.CONFIRM
    assert state.data["grade"] == 9

    completed = await registration_service.confirm_registration(context.user_id)
    assert completed.status == RegistrationStatus.COMPLETED
    assert completed.full_name == "Sardor O‘rmonov"
    assert completed.phone == "+998901234567"
    assert completed.grade == 9

    repeated = await registration_service.start_or_resume_registration(
        telegram_id, "Sardor Ormonov"
    )
    assert repeated.status == RegistrationStatus.ALREADY_REGISTERED
    assert await registration_service.get_active_state(context.user_id) is None


@pytest.mark.asyncio
async def test_resume_and_back_navigation(session_factory) -> None:
    telegram_id = 800002
    context = await registration_service.start_or_resume_registration(
        telegram_id, "Dilnoza Karimova"
    )
    await registration_service.save_full_name(context.user_id, "Dilnoza Karimova")

    resumed = await registration_service.start_or_resume_registration(
        telegram_id, "Dilnoza Karimova"
    )
    assert resumed.status == RegistrationStatus.RESUMED
    assert resumed.step == RegistrationStep.PHONE

    status, state = await registration_service.go_back(context.user_id)
    assert status == RegistrationStatus.RESUMED
    assert state is not None
    assert state.step == RegistrationStep.NAME

    state = await registration_service.save_full_name(context.user_id, "Dilnoza Karimova")
    assert state.step == RegistrationStep.PHONE


@pytest.mark.asyncio
async def test_expired_state_is_removed(session_factory) -> None:
    telegram_id = 800003
    context = await registration_service.start_or_resume_registration(
        telegram_id, "Jasur Toshmatov"
    )

    async with session_factory() as session:
        await session.execute(
            update(UserFsmState)
            .where(UserFsmState.user_id == context.user_id)
            .values(expires_at=registration_service._now())
        )
        await session.commit()

    assert await registration_service.get_active_state(context.user_id) is None

    restarted = await registration_service.start_or_resume_registration(
        telegram_id, "Jasur Toshmatov"
    )
    assert restarted.status == RegistrationStatus.STARTED
    assert restarted.step == RegistrationStep.NAME


@pytest.mark.asyncio
async def test_back_from_first_step_cancels(session_factory) -> None:
    telegram_id = 800004
    context = await registration_service.start_or_resume_registration(
        telegram_id, "Aziza Gofurova"
    )

    status, state = await registration_service.go_back(context.user_id)
    assert status == RegistrationStatus.CANCELLED
    assert state is None
    assert await registration_service.get_active_state(context.user_id) is None


@pytest.mark.asyncio
async def test_invalid_name_does_not_advance_state(session_factory) -> None:
    telegram_id = 800005
    context = await registration_service.start_or_resume_registration(
        telegram_id, "Test Foydalanuvchi"
    )

    with pytest.raises(ValueError):
        await registration_service.save_full_name(context.user_id, "FaqatIsm")

    state = await registration_service.get_active_state(context.user_id)
    assert state is not None
    assert state.step == RegistrationStep.NAME


@pytest.mark.asyncio
async def test_registered_user_is_persisted(session_factory) -> None:
    telegram_id = 800006
    context = await registration_service.start_or_resume_registration(
        telegram_id, "Malika Karimova"
    )
    await registration_service.save_full_name(context.user_id, "Malika Karimova")
    await registration_service.save_phone(context.user_id, "901234567")
    await registration_service.save_grade(context.user_id, 10)
    await registration_service.confirm_registration(context.user_id)

    async with session_factory() as session:
        user = await session.scalar(select(User).where(User.telegram_id == telegram_id))
        assert user is not None
        assert user.full_name == "Malika Karimova"
        assert user.phone == "+998901234567"
        assert user.grade == 10


@pytest.mark.asyncio
async def test_rate_limit_allows_first_start_before_user_exists(
    session_factory, monkeypatch: pytest.MonkeyPatch
) -> None:
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from bot import middlewares

    monkeypatch.setattr(middlewares, "SessionLocal", session_factory)
    handler = AsyncMock(return_value="handled")
    event = SimpleNamespace(from_user=SimpleNamespace(id=800007))

    result = await middlewares.RateLimitMiddleware()(
        handler, event, {}
    )

    assert result == "handled"
    handler.assert_awaited_once_with(event, {})


@pytest.mark.asyncio
async def test_rate_limit_uses_internal_user_id_for_existing_user(
    session_factory, monkeypatch: pytest.MonkeyPatch
) -> None:
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from sqlalchemy import select

    from backend.db.models import UserRateLimit
    from bot import middlewares

    async with session_factory() as session:
        user = User(telegram_id=800008, full_name="Rate Limit Test")
        session.add(user)
        await session.commit()
        internal_user_id = user.id

    monkeypatch.setattr(middlewares, "SessionLocal", session_factory)
    handler = AsyncMock(return_value="handled")
    event = SimpleNamespace(from_user=SimpleNamespace(id=800008))

    result = await middlewares.RateLimitMiddleware()(
        handler, event, {"db_user": user}
    )

    assert result == "handled"
    async with session_factory() as session:
        row = await session.scalar(
            select(UserRateLimit).where(UserRateLimit.user_id == internal_user_id)
        )
        assert row is not None
        assert row.user_id == internal_user_id


@pytest.mark.asyncio
async def test_telegram_registration_flow_uses_matching_internal_id(
    session_factory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Middleware va handler'lar bir xil ichki ID bilan ishlashini tekshiradi."""
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from aiogram.types import Message, Update
    from sqlalchemy import select

    from bot import middlewares
    from bot.handlers import registration as registration_handlers
    from bot.main import build_dispatcher

    telegram_id = 900001  # Bazadagi ichki ID bilan bir xil bo'lishi shart emas.
    monkeypatch.setattr(middlewares, "SessionLocal", session_factory)
    monkeypatch.setattr(registration_service, "SessionLocal", session_factory)
    # Modul darajasidagi router'lar boshqa wiring testida ishlatilgan bo'lishi mumkin.
    from bot.handlers import start as start_handlers

    monkeypatch.setattr(start_handlers.router, "_parent_router", None)
    monkeypatch.setattr(registration_handlers.router, "_parent_router", None)
    from bot.handlers import academy as academy_handlers

    monkeypatch.setattr(academy_handlers.router, "_parent_router", None)
    dp = build_dispatcher()

    async def send_text(text: str, **kwargs) -> None:
        answers.append(text)

    answers: list[str] = []
    message = Message.model_validate(
        {
            "message_id": 1,
            "date": 1700000000,
            "chat": {"id": telegram_id, "type": "private"},
            "from": {
                "id": telegram_id,
                "is_bot": False,
                "first_name": "Test",
                "last_name": "Oquvchi",
                "username": "test_student",
            },
            "text": "/start",
        }
    )
    monkeypatch.setattr(Message, "answer", AsyncMock(side_effect=send_text))
    monkeypatch.setattr(Message, "edit_reply_markup", AsyncMock())

    def make_update(update_id: int, text: str):
        current_message = message.model_copy(update={"text": text})
        return {"update_id": update_id, "message": current_message.model_dump()}

    await dp.feed_update(SimpleNamespace(id=1), Update.model_validate(make_update(1, "/start")))
    assert any("familiya" in text for text in answers)

    for update_id, text in (
        (2, "Test O‘quvchi"),
        (3, "+998 90 123 45 67"),
        (4, "9"),
    ):
        await dp.feed_update(
            SimpleNamespace(id=1), Update.model_validate(make_update(update_id, text))
        )

    async with session_factory() as session:
        state = await session.scalar(select(UserFsmState))
        assert state is not None
        user = await session.scalar(select(User).where(User.telegram_id == telegram_id))
        assert user is not None
        assert state.user_id == user.id
        assert state.state == RegistrationStep.CONFIRM.value
        assert state.data["full_name"] == "Test O‘quvchi"

    # Confirm callback ham aynan shu ichki foydalanuvchini yakunlaydi.
    await registration_handlers.confirm_callback(
        SimpleNamespace(
            from_user=message.from_user,
            message=message,
            answer=AsyncMock(),
        ),
        db_user=user,
    )
    async with session_factory() as session:
        user = await session.scalar(select(User).where(User.telegram_id == telegram_id))
        assert user is not None and user.grade == 9
        assert await session.scalar(select(UserFsmState)) is None
