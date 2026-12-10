"""Ro'yxatdan o'tish qadmlarini boshqarish."""

from __future__ import annotations

from html import escape

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove
from backend.db.models import User

from bot.handlers.academy import academy_keyboard
from bot.handlers.prompts import registration_prompt
from bot.keyboards import BACK_TEXT, restart_keyboard
from bot.services.registration import (
    RegistrationContext,
    StateSnapshot,
    cancel_registration,
    confirm_registration,
    get_active_state,
    go_back,
    save_full_name,
    save_grade,
    save_phone,
    start_or_resume_registration,
)
from bot.states import RegistrationStatus, RegistrationStep
from bot.utils.validation import telegram_display_name

router = Router(name="registration")
router.message.filter(F.chat.type == "private")
router.callback_query.filter(F.message.chat.type == "private")


def _internal_id(
    message: Message | None = None,
    callback: CallbackQuery | None = None,
    db_user: User | None = None,
) -> int | None:
    """Handler uchun ichki users.id ni qaytaradi (Telegram ID emas)."""
    if db_user is not None:
        return int(db_user.id)
    tg_user = callback.from_user if callback is not None else (
        message.from_user if message is not None else None
    )
    if tg_user is None:
        return None
    # Middleware yo'q bo'lsa, xato bilan davom etishdan ko'ra aniq signal beramiz.
    raise RuntimeError("BotUserMiddleware ishlamadi: ichki foydalanuvchi topilmadi.")


def _context_from_snapshot(
    snapshot: StateSnapshot,
    *,
    user_id: int,
    telegram_id: int,
) -> RegistrationContext:
    data = snapshot.data
    return RegistrationContext(
        user_id=user_id,
        telegram_id=telegram_id,
        full_name=str(data.get("full_name", "")),
        phone=str(data["phone"]) if data.get("phone") else None,
        grade=int(data["grade"]) if data.get("grade") is not None else None,
        step=snapshot.step,
        data=dict(data),
        status=RegistrationStatus.RESUMED,
    )


async def _send_prompt(message: Message, context: RegistrationContext) -> None:
    text, keyboard = registration_prompt(context)
    await message.answer(text, reply_markup=keyboard)


async def _send_timeout(message: Message) -> None:
    await message.answer(
        "Ro'yxatdan o'tish 10 daqiqa ichida yakunlanmadi. ⏳\n"
        "Qayta boshlash uchun /start buyrug'ini bosing.",
        reply_markup=restart_keyboard(),
    )


async def _clear_inline_keyboard(callback: CallbackQuery) -> None:
    if not isinstance(callback.message, Message):
        return
    try:
        await callback.message.edit_reply_markup(reply_markup=None)
    except TelegramBadRequest:
        pass


@router.message(Command("cancel"))
async def cancel_command(message: Message, db_user: User | None = None) -> None:
    user_id = _internal_id(message, db_user=db_user)
    if user_id is None:
        return
    await cancel_registration(user_id)
    await message.answer(
        "Ro'yxatdan o'tish bekor qilindi. Qayta boshlash uchun /start bosing.",
        reply_markup=ReplyKeyboardRemove(),
    )


@router.message(F.text == BACK_TEXT)
async def back_button(message: Message, db_user: User | None = None) -> None:
    user_id = _internal_id(message, db_user=db_user)
    if user_id is None:
        return

    status, snapshot = await go_back(user_id)
    if status == RegistrationStatus.CANCELLED or snapshot is None:
        await message.answer(
            "Ro'yxatdan o'tish bekor qilindi. Qayta boshlash uchun /start bosing.",
            reply_markup=ReplyKeyboardRemove(),
        )
        return

    context = _context_from_snapshot(
        snapshot,
        user_id=user_id,
        telegram_id=message.from_user.id,
    )
    await _send_prompt(message, context)


@router.message(F.contact)
async def contact_handler(message: Message, db_user: User | None = None) -> None:
    user_id = _internal_id(message, db_user=db_user)
    if user_id is None or message.contact is None:
        return

    state = await get_active_state(user_id)
    if state is None or state.step != RegistrationStep.PHONE:
        return

    try:
        if message.contact.user_id != message.from_user.id:
            await message.answer(
                "❌ Faqat o'zingizning telefon raqamingizni ulashing. "
                "Raqamni qo'lda ham kiritishingiz mumkin."
            )
            return
        snapshot = await save_phone(
            user_id,
            message.contact.phone_number,
            contact_verified=True,
        )
    except TimeoutError:
        await _send_timeout(message)
        return
    except ValueError as exc:
        await message.answer(f"❌ {exc}\n\nQaytadan urinib ko'ring.")
        return

    context = _context_from_snapshot(
        snapshot,
        user_id=user_id,
        telegram_id=message.from_user.id,
    )
    await _send_prompt(message, context)


@router.message(F.text)
async def registration_text_handler(message: Message, db_user: User | None = None) -> None:
    user_id = _internal_id(message, db_user=db_user)
    if user_id is None or message.text is None:
        return

    state = await get_active_state(user_id)
    if state is None:
        return

    try:
        if state.step == RegistrationStep.NAME:
            snapshot = await save_full_name(user_id, message.text)
        elif state.step == RegistrationStep.PHONE:
            snapshot = await save_phone(user_id, message.text)
        elif state.step == RegistrationStep.GRADE:
            snapshot = await save_grade(user_id, message.text)
        else:
            return
    except TimeoutError:
        await _send_timeout(message)
        return
    except ValueError as exc:
        await message.answer(f"❌ {exc}")
        text, keyboard = registration_prompt(
            _context_from_snapshot(
                state,
                user_id=user_id,
                telegram_id=message.from_user.id,
            )
        )
        await message.answer(text, reply_markup=keyboard)
        return

    context = _context_from_snapshot(
        snapshot,
        user_id=user_id,
        telegram_id=message.from_user.id,
    )
    await _send_prompt(message, context)


@router.callback_query(F.data.startswith("grade:"))
async def grade_callback(callback: CallbackQuery, db_user: User | None = None) -> None:
    await callback.answer()
    user_id = _internal_id(callback=callback, db_user=db_user)
    if user_id is None or callback.data is None:
        return

    raw_grade = callback.data.split(":", maxsplit=1)[1]
    try:
        snapshot = await save_grade(user_id, raw_grade)
    except TimeoutError:
        if isinstance(callback.message, Message):
            await _send_timeout(callback.message)
        return
    except ValueError as exc:
        if isinstance(callback.message, Message):
            await callback.message.answer(f"❌ {exc}")
        return

    await _clear_inline_keyboard(callback)
    if not isinstance(callback.message, Message):
        return
    context = _context_from_snapshot(
        snapshot,
        user_id=user_id,
        telegram_id=callback.from_user.id,
    )
    await _send_prompt(callback.message, context)


@router.callback_query(F.data == "registration:confirm")
async def confirm_callback(callback: CallbackQuery, db_user: User | None = None) -> None:
    await callback.answer()
    user_id = _internal_id(callback=callback, db_user=db_user)
    if user_id is None:
        return

    try:
        await confirm_registration(user_id)
    except TimeoutError:
        if isinstance(callback.message, Message):
            await _send_timeout(callback.message)
        return
    except ValueError as exc:
        if isinstance(callback.message, Message):
            await callback.message.answer(f"❌ {exc}\n\n/start orqali qayta urinib ko'ring.")
        return

    await _clear_inline_keyboard(callback)
    if not isinstance(callback.message, Message):
        return
    await callback.message.answer(
        "Tayyor! ✅\n\n"
        "Siz Aqldor marafoniga muvaffaqiyatli ro'yxatdan o'tdingiz.\n"
        "Marafon 14–18 dekabrda bo'ladi. Eslatmalarni yuboraman.",
        reply_markup=academy_keyboard(),
    )


@router.callback_query(F.data == "registration:back")
async def back_callback(callback: CallbackQuery, db_user: User | None = None) -> None:
    await callback.answer()
    user_id = _internal_id(callback=callback, db_user=db_user)
    if user_id is None:
        return

    status, snapshot = await go_back(user_id)
    await _clear_inline_keyboard(callback)
    if not isinstance(callback.message, Message):
        return

    if status == RegistrationStatus.CANCELLED or snapshot is None:
        await callback.message.answer(
            "Ro'yxatdan o'tish bekor qilindi. Qayta boshlash uchun /start bosing.",
            reply_markup=ReplyKeyboardRemove(),
        )
        return

    context = _context_from_snapshot(
        snapshot,
        user_id=user_id,
        telegram_id=callback.from_user.id,
    )
    await _send_prompt(callback.message, context)


@router.callback_query(F.data == "registration:restart")
async def restart_callback(callback: CallbackQuery) -> None:
    await callback.answer()
    if callback.from_user.id is None or not isinstance(callback.message, Message):
        return

    tg_user = callback.from_user
    display_name = telegram_display_name(
        tg_user.first_name,
        tg_user.last_name,
        tg_user.username,
        tg_user.id,
    )
    context = await start_or_resume_registration(tg_user.id, display_name)
    await _clear_inline_keyboard(callback)

    if context.status == RegistrationStatus.ALREADY_REGISTERED:
        await callback.message.answer(
            "Siz allaqachon ro'yxatdan o'tgansiz. ✅\n\n"
            f"👤 <b>{escape(context.full_name)}</b>\n"
            f"📞 <b>{escape(context.phone or '')}</b>\n"
            f"🎓 <b>{context.grade}-sinf</b>",
            reply_markup=ReplyKeyboardRemove(),
        )
        return

    await _send_prompt(callback.message, context)


@router.message()
async def fallback_message_handler(message: Message, db_user: User | None = None) -> None:
    """Ro'yxatdan o'tish bo'lmagan yoki noma'lum xabarga tushunarli javob beradi."""
    user_id = _internal_id(message, db_user=db_user)
    if user_id is None:
        return

    state = await get_active_state(user_id)
    if state is not None and state.step == RegistrationStep.CONFIRM:
        await message.answer("Iltimos, «✅ Tasdiqlash» yoki «⬅️ Orqaga» tugmasini bosing.")
        return

    await message.answer("Ro'yxatdan o'tish uchun /start buyrug'ini bosing.")
