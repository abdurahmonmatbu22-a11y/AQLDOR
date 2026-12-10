"""Global xato ushlash va adminga xabar berish."""

from __future__ import annotations

import logging
from html import escape

from aiogram import Bot, Dispatcher
from aiogram.exceptions import TelegramAPIError
from aiogram.types import CallbackQuery, ErrorEvent, Message

from backend.config import get_settings
from bot.logging_config import redact_secrets

logger = logging.getLogger(__name__)


async def _notify_admins(bot: Bot, exc: Exception) -> None:
    settings = get_settings()
    if not settings.admin_ids:
        return

    text = (
        "⚠️ <b>Aqldor bot xatosi</b>\n\n"
        f"<code>{escape(type(exc).__name__)}</code>\n"
        f"<code>{escape(redact_secrets(str(exc)))[:2500]}</code>"
    )
    for admin_id in settings.admin_ids:
        try:
            await bot.send_message(admin_id, text)
        except TelegramAPIError:
            logger.exception("Adminga xato haqida xabar yuborib bo'lmadi: %s", admin_id)


async def _notify_user(event: ErrorEvent) -> None:
    update = event.update
    message: Message | None = None
    callback: CallbackQuery | None = None

    if update.message is not None:
        message = update.message
    elif update.callback_query is not None:
        callback = update.callback_query
        if isinstance(callback.message, Message):
            message = callback.message

    try:
        if callback is not None:
            await callback.answer(
                "Kechirasiz, xatolik yuz berdi. Qayta urinib ko'ring.",
                show_alert=True,
            )
        elif message is not None:
            await message.answer("Kechirasiz, xatolik yuz berdi. Qayta urinib ko'ring.")
    except TelegramAPIError:
        logger.exception("Foydalanuvchiga xato xabarini yuborib bo'lmadi")


def register_error_handler(dp: Dispatcher) -> None:
    @dp.errors()
    async def global_error_handler(event: ErrorEvent, bot: Bot) -> bool:
        exc = event.exception
        logger.error(
            "Update %s ichida xato: %s",
            getattr(event.update, "update_id", "unknown"),
            exc,
            exc_info=(type(exc), exc, exc.__traceback__),
        )
        await _notify_admins(bot, exc)
        await _notify_user(event)
        return True
