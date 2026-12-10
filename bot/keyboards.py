"""Ro'yxatdan o'tish uchun Telegram klaviaturalari."""

from __future__ import annotations

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from bot.states import RegistrationStep

BACK_TEXT = "⬅️ Orqaga"
PHONE_TEXT = "📞 Telefon raqamni ulashish"
CONFIRM_TEXT = "✅ Tasdiqlash"
RESTART_TEXT = "♻️ Qayta boshlash"


def name_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=BACK_TEXT)]],
        resize_keyboard=True,
        one_time_keyboard=True,
        input_field_placeholder="Ism va familiyangiz",
    )


def phone_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=PHONE_TEXT, request_contact=True)],
            [KeyboardButton(text=BACK_TEXT)],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
        input_field_placeholder="+998 90 123 45 67",
    )


def grade_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=str(grade), callback_data=f"grade:{grade}")
                for grade in range(7, 12)
            ],
            [InlineKeyboardButton(text=BACK_TEXT, callback_data="registration:back")],
        ]
    )


def confirm_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=CONFIRM_TEXT, callback_data="registration:confirm")],
            [InlineKeyboardButton(text=BACK_TEXT, callback_data="registration:back")],
        ]
    )


def restart_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=RESTART_TEXT, callback_data="registration:restart")]
        ]
    )


def keyboard_for_step(
    step: RegistrationStep,
) -> InlineKeyboardMarkup | ReplyKeyboardMarkup:
    if step == RegistrationStep.NAME:
        return name_keyboard()
    if step == RegistrationStep.PHONE:
        return phone_keyboard()
    if step == RegistrationStep.GRADE:
        return grade_keyboard()
    return confirm_keyboard()
