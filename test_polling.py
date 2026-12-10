"""Custom Telegram polling testlari."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from bot import polling


@pytest.mark.asyncio
async def test_custom_polling_feeds_update_and_stops(monkeypatch: pytest.MonkeyPatch) -> None:
    raw_update = {
        "update_id": 100,
        "message": {
            "message_id": 1,
            "date": 1700000000,
            "chat": {"id": 1, "type": "private"},
            "from": {"id": 1, "is_bot": False, "first_name": "Test"},
            "text": "/start",
        },
    }
    batches = iter([[raw_update], []])
    monkeypatch.setattr(
        polling,
        "_fetch_updates",
        lambda *args, **kwargs: next(batches),
    )

    stop_event = asyncio.Event()
    bot = SimpleNamespace(id=1)
    dp = SimpleNamespace(
        resolve_used_update_types=lambda: ["message"],
        feed_update=AsyncMock(side_effect=lambda *args: stop_event.set()),
    )

    await polling.custom_polling(
        bot,
        dp,
        token="test-token",
        polling_timeout=1,
        stop_event=stop_event,
    )

    dp.feed_update.assert_awaited_once()
    update = dp.feed_update.await_args.args[1]
    assert update.update_id == 100
    assert update.message is not None
    assert update.message.text == "/start"
