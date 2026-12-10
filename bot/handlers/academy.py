"""Aqldor uchun Telegram bot kirish nuqtasi."""

from __future__ import annotations

import logging
from urllib.parse import urlparse

import httpx
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from backend.config import get_settings
from backend.db.models import User
from bot.handlers.prompts import registration_prompt
from bot.services.registration import start_or_resume_registration
from bot.states import RegistrationStatus
from bot.utils.validation import telegram_display_name

logger = logging.getLogger(__name__)
router = Router(name="academy")
router.message.filter(F.chat.type == "private")


def academy_keyboard(login_url: str | None = None) -> InlineKeyboardMarkup:
    if not login_url:
        return InlineKeyboardMarkup(
            inline_keyboard=[[
                InlineKeyboardButton(
                    text="🌐 Aqldor saytiga kirish",
                    callback_data="academy:enter",
                )
            ]]
        )
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="🌐 Saytga kirish", url=login_url)]]
    )


async def send_academy_link(message: Message, db_user: User) -> None:
    """Tasdiqlangan Telegram hisobi uchun bir martalik sayt havolasini yuboradi."""
    settings = get_settings()
    if not settings.academy_bot_api_key:
        await message.answer("Aqldor hali sozlanmagan. Keyinroq urinib ko‘ring.")
        return
    if urlparse(settings.academy_web_public_url).hostname in {"localhost", "127.0.0.1"}:
        await message.answer(
            "🎓 <b>Aqldor</b> sayti tayyor, hozir test rejimida.\n\n"
            "Telegram orqali kirish havolasi haqiqiy domen qo‘shilgach yoqiladi. "
            "Hozir saytni Arena preview orqali ko‘rishingiz mumkin."
        )
        return
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(
                f"{settings.academy_api_url.rstrip('/')}/internal/telegram/link",
                headers={"X-Bot-Key": settings.academy_bot_api_key},
                json={
                    "telegram_id": db_user.telegram_id,
                    "full_name": db_user.full_name,
                    "phone": db_user.phone,
                },
            )
        response.raise_for_status()
        login_url = response.json()["login_url"]
    except (httpx.HTTPError, ValueError, KeyError):
        # Havola ichida token bo'lgani uchun HTTP xato matnini logga yozmaymiz.
        logger.exception("Aqldor login havolasini yaratib bo‘lmadi")
        await message.answer("Saytga kirish havolasini yaratib bo‘lmadi. Keyinroq urinib ko‘ring.")
        return

    await message.answer(
        "🎓 <b>Aqldor</b>\n\n"
        "Sodda tushuncha, aniq natija, tizimli o‘sish.\n\n"
        "Shaxsiy kirish havolangiz tayyor. Havola <b>10 daqiqa</b> va "
        "<b>bir marta</b> ishlaydi. Uni hech kim bilan ulashmang.",
        reply_markup=academy_keyboard(login_url),
    )


@router.message(Command("akademiya"))
async def academy_command(message: Message, db_user: User | None = None) -> None:
    if db_user is not None and db_user.phone and db_user.grade is not None:
        await send_academy_link(message, db_user)
        return

    # Platforma ham bir xil Telegram ro'yxatdan o'tishidan foydalanadi.
    if message.from_user is None:
        return
    display_name = telegram_display_name(
        message.from_user.first_name,
        message.from_user.last_name,
        message.from_user.username,
        message.from_user.id,
    )
    context = await start_or_resume_registration(message.from_user.id, display_name)
    if context.status == RegistrationStatus.ALREADY_REGISTERED:
        if db_user is not None:
            await send_academy_link(message, db_user)
        return
    text, keyboard = registration_prompt(context)
    await message.answer(
        "Aqldor saytiga kirish uchun avval Telegram botda ro‘yxatdan o‘ting.\n\n" + text,
        reply_markup=keyboard,
    )


@router.callback_query(lambda callback: callback.data == "academy:enter")
async def academy_enter_callback(
    callback: CallbackQuery, db_user: User | None = None
) -> None:
    await callback.answer()
    if not isinstance(callback.message, Message):
        return
    if db_user is None or not db_user.phone or db_user.grade is None:
        await callback.message.answer("Avval ro‘yxatdan o‘ting: /start")
        return
    await send_academy_link(callback.message, db_user)
