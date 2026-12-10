"""Telegram long polling uchun barqaror implementatsiya.

aiogram ning standart long polling'i ba'zi sandbox/proxy tarmoqlarida
uzoq request'ni yo'qotib qo'yishi mumkin. Bu modul qisqa timeout va
aniq retry mantiqi bilan ishlaydi.
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from aiogram import Bot, Dispatcher
from aiogram.types import Update

logger = logging.getLogger(__name__)


class TelegramConflictError(RuntimeError):
    """Boshqa bot instansiyasi polling qilayotgani haqida xato (409)."""


class TelegramRateLimitError(RuntimeError):
    """Telegram 429 xatosi."""

    def __init__(self, retry_after: int) -> None:
        self.retry_after = retry_after
        super().__init__(f"Telegram rate limit: {retry_after} sekund kutish kerak.")


def _fetch_updates(
    token: str,
    *,
    offset: int,
    timeout: int,
    allowed_updates: list[str],
) -> list[dict[str, Any]]:
    params = {
        "timeout": timeout,
        "allowed_updates": json.dumps(allowed_updates),
    }
    if offset:
        params["offset"] = offset

    request = Request(
        f"https://api.telegram.org/bot{token}/getUpdates?{urlencode(params)}",
        headers={"User-Agent": "Aqldor-Bot/1.0"},
    )
    try:
        with urlopen(request, timeout=timeout + 15) as response:
            payload = json.load(response)
    except HTTPError as exc:
        raw_body = exc.read().decode("utf-8", errors="replace")
        try:
            error_payload = json.loads(raw_body)
        except json.JSONDecodeError:
            error_payload = {}

        if exc.code == 409:
            raise TelegramConflictError(
                error_payload.get("description", "Boshqa polling instansiyasi mavjud.")
            ) from exc
        if exc.code == 429:
            retry_after = int(
                error_payload.get("parameters", {}).get("retry_after", 5)
            )
            raise TelegramRateLimitError(retry_after) from exc
        raise RuntimeError(
            f"Telegram getUpdates HTTP xatosi: {exc.code} {raw_body[:500]}"
        ) from exc
    except URLError as exc:
        raise ConnectionError(f"Telegram tarmog‘iga ulanishda xato: {exc}") from exc

    if not payload.get("ok"):
        raise RuntimeError(f"Telegram getUpdates xatosi: {payload}")
    return payload.get("result", [])


async def custom_polling(
    bot: Bot,
    dp: Dispatcher,
    *,
    token: str,
    polling_timeout: int = 10,
    stop_event: asyncio.Event | None = None,
) -> None:
    """Update'larni qisqa timeout bilan olib, dispatcher'ga uzatadi."""
    offset = 0
    allowed_updates = dp.resolve_used_update_types()
    tasks: set[asyncio.Task[Any]] = set()
    user_locks: dict[int, asyncio.Lock] = {}

    def task_done(task: asyncio.Task[Any]) -> None:
        tasks.discard(task)
        if not task.cancelled() and task.exception() is not None:
            logger.error(
                "Update ishlashda xato: %s",
                task.exception(),
                exc_info=(type(task.exception()), task.exception(), task.__traceback__),
            )

    async def dispatch(update: Update) -> None:
        # Bir foydalanuvchining update'lari navbat bilan, har xil
        # foydalanuvchilarning update'lari esa parallel ishlanadi.
        source = update.message or update.callback_query
        tg_user = getattr(source, "from_user", None)
        key = tg_user.id if tg_user is not None else update.update_id
        lock = user_locks.setdefault(key, asyncio.Lock())
        async with lock:
            await dp.feed_update(bot, update)

    while stop_event is None or not stop_event.is_set():
        try:
            raw_updates = await asyncio.to_thread(
                _fetch_updates,
                token,
                offset=offset,
                timeout=polling_timeout,
                allowed_updates=allowed_updates,
            )
            for raw_update in raw_updates:
                offset = max(offset, int(raw_update["update_id"]) + 1)
                update = Update.model_validate(raw_update, context={"bot": bot})
                # Bir foydalanuvchi antispam kutilayotganida boshqalar
                # to'xtab qolmasligi uchun update'lar parallel ishlanadi.
                task = asyncio.create_task(dispatch(update))
                tasks.add(task)
                task.add_done_callback(task_done)
        except asyncio.CancelledError:
            raise
        except TelegramConflictError:
            logger.critical("Telegram 409: boshqa bot instansiyasi ishlayapti.")
            raise
        except TelegramRateLimitError as exc:
            logger.warning("Telegram 429: %s sekund kutiladi", exc.retry_after)
            await asyncio.sleep(exc.retry_after)
        except (TimeoutError, ConnectionError) as exc:
            logger.warning("Polling tarmoq xatosi; qayta uriniladi: %s", exc)
            await asyncio.sleep(1)
        except Exception:
            logger.exception("Polling xatosi; 5 sekunddan keyin qayta uriniladi")
            await asyncio.sleep(5)
    if tasks:
        await asyncio.gather(*tasks, return_exceptions=True)
