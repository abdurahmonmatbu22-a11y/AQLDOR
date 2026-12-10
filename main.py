"""Aqldor Telegram bot kirish nuqtasi.

Ishga tushirish:
    python -m bot.main
"""

from __future__ import annotations

import asyncio
import logging
import signal
import time
from pathlib import Path
from contextlib import suppress

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from backend.config import get_settings
from backend.db.session import engine
from bot.handlers.academy import router as academy_router
from bot.handlers.errors import register_error_handler
from bot.handlers.registration import router as registration_router
from bot.handlers.start import router as start_router
from bot.logging_config import setup_logging
from bot.middlewares import (
    BotUserMiddleware,
    IdempotencyMiddleware,
    RateLimitMiddleware,
    UpdateLogMiddleware,
)
from bot.polling import custom_polling
from bot.services.registration import cleanup_expired_states

logger = logging.getLogger(__name__)


async def _heartbeat_loop() -> None:
    """Docker healthcheck uchun jonli yuraketni yozadi."""
    path = Path("/tmp/ilmzor-bot-heartbeat")
    while True:
        path.write_text(str(int(time.time())), encoding="utf-8")
        await asyncio.sleep(15)


async def _cleanup_loop() -> None:
    """Muddati o'tgan ro'yxatdan o'tish holatlarini davriy tozalaydi."""
    while True:
        try:
            removed = await cleanup_expired_states()
            if removed:
                logger.info("Muddati o'tgan %s ta holat o'chirildi", removed)
        except Exception:
            logger.exception("FSM holatlarini tozalashda xato")
        await asyncio.sleep(60)


def build_dispatcher() -> Dispatcher:
    dp = Dispatcher()

    # Update darajasidagi middleware'lar.
    dp.update.outer_middleware(UpdateLogMiddleware())
    dp.update.outer_middleware(IdempotencyMiddleware())

    # Message va callback darajasidagi middleware'lar.
    user_middleware = BotUserMiddleware()
    rate_limit_middleware = RateLimitMiddleware()
    for observer in (dp.message, dp.callback_query):
        observer.outer_middleware(user_middleware)
        observer.outer_middleware(rate_limit_middleware)

    dp.include_router(start_router)
    dp.include_router(academy_router)
    dp.include_router(registration_router)
    register_error_handler(dp)
    return dp


async def main() -> None:
    setup_logging()
    settings = get_settings()

    if not settings.telegram_bot_token:
        raise SystemExit(
            "TELEGRAM_BOT_TOKEN .env faylda berilmagan. Avval @BotFather dan token oling."
        )

    bot = Bot(
        token=settings.telegram_bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = build_dispatcher()
    cleanup_task = asyncio.create_task(_cleanup_loop(), name="fsm-cleanup")
    heartbeat_task = asyncio.create_task(_heartbeat_loop(), name="heartbeat")
    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(sig, stop_event.set)
        except NotImplementedError:
            pass

    try:
        await bot.delete_webhook(drop_pending_updates=False)
        logger.info("Aqldor bot ishga tushdi")
        await custom_polling(
            bot,
            dp,
            token=settings.telegram_bot_token,
            polling_timeout=min(settings.polling_timeout_seconds, 10),
            stop_event=stop_event,
        )
    finally:
        logger.info("Bot to'xtatilmoqda...")
        heartbeat_task.cancel()
        cleanup_task.cancel()
        for task in (heartbeat_task, cleanup_task):
            with suppress(asyncio.CancelledError):
                await task
        await dp.shutdown()
        await bot.session.close()
        await engine.dispose()
        logger.info("Bot to'xtatildi")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        pass
