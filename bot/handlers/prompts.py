"""Ro'yxatdan o'tish qadmlari uchun matn va klaviatura."""

from __future__ import annotations

from html import escape

from aiogram.types import InlineKeyboardMarkup, ReplyKeyboardMarkup

from bot.keyboards import keyboard_for_step
from bot.services.registration import RegistrationContext
from bot.states import RegistrationStep, RegistrationStatus


def registration_prompt(
    context: RegistrationContext,
) -> tuple[str, InlineKeyboardMarkup | ReplyKeyboardMarkup]:
    step = context.step
    data = context.data

    if step == RegistrationStep.NAME:
        text = (
            "Assalomu alaykum! 👋\n"
            "Aqldor marafoniga xush kelibsiz.\n\n"
            "Ism va familiyangizni yozing:"
        )
    elif step == RegistrationStep.PHONE:
        text = (
            "Telefon raqamingizni yuboring.\n\n"
            "Pastdagi <b>📞 Telefon raqamni ulashish</b> tugmasini bosishingiz yoki "
            "qo'lda kiritingishingiz mumkin.\n\n"
            "Namuna: <code>+998 90 123 45 67</code>"
        )
    elif step == RegistrationStep.GRADE:
        text = "Sinfingizni tanlang:"
    else:
        text = (
            "Ma'lumotlaringizni tekshiring:\n\n"
            f"👤 <b>{escape(str(data.get('full_name', '')))}</b>\n"
            f"📞 <b>{escape(str(data.get('phone', '')))}</b>\n"
            f"🎓 <b>{escape(str(data.get('grade', '')))}-sinf</b>\n\n"
            "Hammasi to'g'rimi?"
        )

    if context.status == RegistrationStatus.RESUMED:
        text = "Ro'yxatdan o'tishni davom ettiramiz.\n\n" + text

    return text, keyboard_for_step(step)
