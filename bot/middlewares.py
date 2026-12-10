"""Telegram update'lar uchun idempotentlik, antispam va bloklash middleware'lari."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from backend.db.resilience import database_retry
from backend.db.models import ProcessedUpdate, User, UserRateLimit
from backend.db.session import SessionLocal

logger = logging.getLogger(__name__)

Handler = Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]]


class UpdateLogMiddleware(BaseMiddleware):
    """Kelgan update'larni xatolarsiz kuzatish uchun qisqa log yozadi."""

    async def __call__(self, handler: Handler, event: TelegramObject, data: dict[str, Any]) -> Any:
        logger.info(
            "Update qabul qilindi: id=%s type=%s",
            getattr(event, "update_id", "unknown"),
            type(event).__name__,
        )
        return await handler(event, data)


class IdempotencyMiddleware(BaseMiddleware):
    """Har bir Telegram update_id faqat bir marta ishlanadi."""

    @database_retry
    async def __call__(self, handler: Handler, event: TelegramObject, data: dict[str, Any]) -> Any:
        update_id = getattr(event, "update_id", None)
        if update_id is None:
            return await handler(event, data)

        try:
            async with SessionLocal() as session:
                async with session.begin():
                    session.add(ProcessedUpdate(update_id=update_id))
        except IntegrityError:
            logger.info("Takroriy update o'tkazib yuborildi: %s", update_id)
            return None

        try:
            return await handler(event, data)
        except Exception:
            # Xato yuz bergan update qayta urinish imkonini yo'qotmasin.
            async with SessionLocal() as session:
                async with session.begin():
                    await session.execute(
                        delete(ProcessedUpdate).where(ProcessedUpdate.update_id == update_id)
                    )
            raise


class BotUserMiddleware(BaseMiddleware):
    """Telegram ID'ni ichki users.id ga aylantiradi va handler'ga uzatadi.

    Handler'lar faqat `data["db_user"].id` bilan ishlashi shart. Aks holda
    katta Telegram ID va kichik bazadagi ID aralashtiriladi.
    """

    @database_retry
    async def __call__(self, handler: Handler, event: TelegramObject, data: dict[str, Any]) -> Any:
        tg_user = getattr(event, "from_user", None)
        if tg_user is None:
            return await handler(event, data)

        async with SessionLocal() as session:
            db_user = await session.scalar(
                select(User).where(User.telegram_id == tg_user.id)
            )
        data["db_user"] = db_user

        if db_user is not None and db_user.is_blocked:
            if isinstance(event, Message):
                await event.answer("Sizning hisobingiz bloklangan. Admin bilan bog'laning.")
            elif isinstance(event, CallbackQuery):
                await event.answer("Hisobingiz bloklangan.", show_alert=True)
            return None
        return await handler(event, data)


class RateLimitMiddleware(BaseMiddleware):
    """3 sekundda 1 xabar va 1 daqiqada 20 xabar cheklovi."""

    def __init__(self, min_interval_seconds: int = 3, max_per_minute: int = 20) -> None:
        self.min_interval = timedelta(seconds=min_interval_seconds)
        self.max_per_minute = max_per_minute

    @database_retry
    async def __call__(self, handler: Handler, event: TelegramObject, data: dict[str, Any]) -> Any:
        db_user = data.get("db_user")
        if db_user is None:
            # Birinchi /start: foydalanuvchi hali yaratilmagan.
            return await handler(event, data)

        now = datetime.now(timezone.utc)
        delay_seconds = 0.0
        blocked = False

        async with SessionLocal() as session:
            async with session.begin():
                row = await session.scalar(
                    select(UserRateLimit)
                    .where(UserRateLimit.user_id == db_user.id)
                    .with_for_update()
                )
                if row is None:
                    row = UserRateLimit(
                        user_id=db_user.id,
                        window_started_at=now,
                        message_count=1,
                        updated_at=now,
                    )
                    session.add(row)
                else:
                    if row.blocked_until is not None and row.blocked_until > now:
                        blocked = True
                    elif now - row.window_started_at >= timedelta(minutes=1):
                        row.window_started_at = now
                        row.message_count = 1
                        row.blocked_until = None
                    else:
                        if row.message_count >= self.max_per_minute:
                            row.blocked_until = now + timedelta(minutes=1)
                            row.window_started_at = now
                            row.message_count = 0
                            blocked = True
                        else:
                            row.message_count += 1

                    # Avvalgi vaqtdan oralig'ni hisoblab, keyin yangilaymiz.
                    previous_message_at = row.updated_at or row.window_started_at
                    row.updated_at = now
                    if not blocked:
                        elapsed = now - previous_message_at
                        if elapsed < self.min_interval:
                            delay_seconds = (self.min_interval - elapsed).total_seconds()

        if blocked:
            if isinstance(event, Message):
                await event.answer("Juda ko'p xabar yubordingiz. 1 daqiqadan keyin urinib ko'ring.")
            elif isinstance(event, CallbackQuery):
                await event.answer("1 daqiqadan keyin urinib ko'ring.", show_alert=True)
            return None

        if delay_seconds > 0:
            await asyncio.sleep(delay_seconds)

        return await handler(event, data)
