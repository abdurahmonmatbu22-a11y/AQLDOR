"""Aqldor Telegram bot kirish handlerlarini tekshiradi."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend.config import get_settings
from bot.handlers import academy


@pytest.mark.asyncio
async def test_academy_sends_single_use_url_without_exposing_token_in_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "academy_bot_api_key", "test-secret")
    monkeypatch.setattr(settings, "academy_api_url", "http://academy.test")
    monkeypatch.setattr(settings, "academy_web_public_url", "https://academy.test")

    response = SimpleNamespace(
        raise_for_status=lambda: None,
        json=lambda: {"login_url": "https://academy.test/auth/telegram?token=secret-value"},
    )
    client = SimpleNamespace(post=AsyncMock(return_value=response))

    class FakeClient:
        def __init__(self, **kwargs) -> None:
            self.kwargs = kwargs

        async def __aenter__(self):
            return client

        async def __aexit__(self, *args):
            return None

    monkeypatch.setattr(academy.httpx, "AsyncClient", FakeClient)
    message = SimpleNamespace(answer=AsyncMock())
    user = SimpleNamespace(
        telegram_id=123456, full_name="Ali Valiyev", phone="+998901234567"
    )

    await academy.send_academy_link(message, user)

    client.post.assert_awaited_once()
    assert client.post.await_args.kwargs["headers"]["X-Bot-Key"] == "test-secret"
    sent_text = message.answer.await_args.args[0]
    assert "secret-value" not in sent_text
    assert "10 daqiqa" in sent_text
    keyboard = message.answer.await_args.kwargs["reply_markup"]
    assert keyboard.inline_keyboard[0][0].url.endswith("token=secret-value")


@pytest.mark.asyncio
async def test_academy_api_failure_is_friendly(monkeypatch: pytest.MonkeyPatch) -> None:
    import httpx

    settings = get_settings()
    monkeypatch.setattr(settings, "academy_bot_api_key", "test-secret")
    monkeypatch.setattr(settings, "academy_api_url", "http://academy.test")
    monkeypatch.setattr(settings, "academy_web_public_url", "https://academy.test")

    class FakeClient:
        def __init__(self, **kwargs) -> None:
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def post(self, *args, **kwargs):
            raise httpx.ConnectError("connection failed")

    monkeypatch.setattr(academy.httpx, "AsyncClient", FakeClient)
    message = SimpleNamespace(answer=AsyncMock())
    user = SimpleNamespace(
        telegram_id=123456, full_name="Ali Valiyev", phone="+998901234567"
    )
    await academy.send_academy_link(message, user)
    assert "yaratib bo‘lmadi" in message.answer.await_args.args[0]
