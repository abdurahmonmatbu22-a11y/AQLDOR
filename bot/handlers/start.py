"""/start buyrug'i va ro'yxatdan o'tishni boshlash/davom ettirish."""

from __future__ import annotations

from html import escape

from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.types import Message, ReplyKeyboardRemove

from bot.handlers.prompts import registration_prompt
from bot.services.registration import start_or_resume_registration
from bot.states import RegistrationStatus
from bot.utils.validation import telegram_display_name

router = Router(name="start")


@router.message(CommandStart(), F.chat.type == "private")
async def start_command(message: Message) -> None:
    if message.from_user is None:
        return

    tg_user = message.from_user
    display_name = telegram_display_name(
        tg_user.first_name,
        tg_user.last_name,
        tg_user.username,
        tg_user.id,
    )
    context = await start_or_resume_registration(tg_user.id, display_name)

    if context.status == RegistrationStatus.ALREADY_REGISTERED:
        await message.answer(
            "Siz allaqachon ro'yxatdan o'tgansiz. ✅\n\n"
            f"👤 <b>{escape(context.full_name)}</b>\n"
            f"📞 <b>{escape(context.phone or '')}</b>\n"
            f"🎓 <b>{context.grade}-sinf</b>\n\n"
            "Ma'lumotlaringiz saqlanadi. Marafon 14–18 dekabrda boshlanadi.",
            reply_markup=ReplyKeyboardRemove(),
        )
        return

    text, keyboard = registration_prompt(context)
    await message.answer(text, reply_markup=keyboard)
