"""Telefon, ism va sinf kiritishni tekshirish."""

from __future__ import annotations

import re

_PHONE_ALLOWED = re.compile(r"^[+\d\s()\-]+$")
_NAME_PART = re.compile(r"^[^\W\d_]+(?:['’‘ʻ\-][^\W\d_]+)*$", re.UNICODE)


def normalize_full_name(value: str) -> str:
    """Ism-familiyani tozalaydi va tekshiradi.

    Qaytaradi: tozalangan ism-familiya.
    Xato bo'lsa: ValueError.
    """
    normalized = " ".join(value.strip().split())
    if not 5 <= len(normalized) <= 150:
        raise ValueError("Ism va familiya 5–150 belgidan iborat bo'lishi kerak.")

    parts = normalized.split()
    if len(parts) < 2:
        raise ValueError("Iltimos, ism va familiyangizni birga yozing.")

    for part in parts:
        if not _NAME_PART.fullmatch(part):
            raise ValueError("Ismda faqat harflar, apostrof yoki chiziqcha bo'lishi kerak.")

    return normalized


def normalize_phone(value: str) -> str:
    """O'zbekiston telefon raqamini +998XXXXXXXXX ko'rinishiga o'tkazadi.

    Qabul qilinadi:
      +998 90 123 45 67
      998901234567
      90 123 45 67
      (90) 123-45-67
    """
    raw = value.strip()
    if not raw or not _PHONE_ALLOWED.fullmatch(raw):
        raise ValueError("Telefon raqamini faqat raqamlar bilan kiriting.")

    digits = re.sub(r"\D", "", raw)
    if len(digits) == 12 and digits.startswith("998"):
        national = digits[3:]
    elif len(digits) == 11 and digits.startswith("8"):
        national = digits[1:]
    elif len(digits) == 9:
        national = digits
    else:
        raise ValueError(
            "Telefon raqam noto'g'ri. Namuna: +998 90 123 45 67 yoki 90 123 45 67."
        )

    if not re.fullmatch(r"[3-9]\d{8}", national):
        raise ValueError("Telefon raqam formati noto'g'ri. Qaytadan urinib ko'ring.")

    return f"+998{national}"


def parse_grade(value: str | int) -> int:
    """Sinfni 7..11 oralig'ida tekshiradi."""
    try:
        grade = int(str(value).strip())
    except (TypeError, ValueError) as exc:
        raise ValueError("Sinf 7, 8, 9, 10 yoki 11 bo'lishi kerak.") from exc

    if grade not in {7, 8, 9, 10, 11}:
        raise ValueError("Sinf 7, 8, 9, 10 yoki 11 bo'lishi kerak.")
    return grade


def telegram_display_name(
    first_name: str | None, last_name: str | None, username: str | None, user_id: int
) -> str:
    """Vaqtinchalik `users.full_name` qiymatini yaratadi."""
    full_name = " ".join(part for part in (first_name, last_name) if part).strip()
    if full_name:
        return full_name[:150]
    if username:
        return f"@{username}"[:150]
    return f"Foydalanuvchi {user_id}"
