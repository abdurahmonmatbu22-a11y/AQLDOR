"""DB retry, healthcheck va maxfiylik testlari."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock

import pytest
from sqlalchemy.exc import OperationalError

from backend.db.resilience import database_retry


@pytest.mark.asyncio
async def test_database_retry_recovers_after_operational_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sleep = AsyncMock()
    monkeypatch.setattr(asyncio, "sleep", sleep)
    operation = AsyncMock(side_effect=[OperationalError("DB", {}, Exception()), "ok"])

    @database_retry
    async def wrapped():
        return await operation()

    assert await wrapped() == "ok"
    assert operation.await_count == 2
    sleep.assert_awaited_once_with(1)


@pytest.mark.asyncio
async def test_database_retry_stops_after_four_attempts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(asyncio, "sleep", AsyncMock())
    operation = AsyncMock(side_effect=OperationalError("DB", {}, Exception()))

    @database_retry
    async def wrapped():
        return await operation()

    with pytest.raises(OperationalError):
        await wrapped()
    assert operation.await_count == 4


def test_secret_redaction(monkeypatch: pytest.MonkeyPatch) -> None:
    from backend.config import get_settings
    from bot.logging_config import redact_secrets

    settings = get_settings()
    monkeypatch.setattr(settings, "telegram_bot_token", "123456:secret-token-value")
    monkeypatch.setattr(settings, "database_url", "postgresql+asyncpg://u:password@db/x")
    text = "token=123456:secret-token-value u:password error"
    redacted = redact_secrets(text)
    assert "secret-token" not in redacted
    assert "password" not in redacted
    assert redacted.count("[REDACTED]") == 2
