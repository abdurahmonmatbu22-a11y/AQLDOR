"""Telefon, ism va sinf validatsiya testlari."""

from __future__ import annotations

import pytest

from bot.utils.validation import (
    normalize_full_name,
    normalize_phone,
    parse_grade,
    telegram_display_name,
)


@pytest.mark.parametrize(
    "raw",
    [
        "+998 90 123 45 67",
        "998901234567",
        "90 123 45 67",
        "(90) 123-45-67",
        "+998901234567",
    ],
)
def test_normalize_phone_accepts_uzbek_formats(raw: str) -> None:
    assert normalize_phone(raw) == "+998901234567"


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "abc",
        "+998 90 123 45 6",
        "+998 90 123 45 678",
        "+997 90 123 45 67",
        "123456789",
    ],
)
def test_normalize_phone_rejects_invalid_values(raw: str) -> None:
    with pytest.raises(ValueError):
        normalize_phone(raw)


def test_normalize_full_name_accepts_uzbek_characters() -> None:
    assert normalize_full_name("  Sardor   O‘rmonov  ") == "Sardor O‘rmonov"
    assert normalize_full_name("Aziza G'ofurova") == "Aziza G'ofurova"


@pytest.mark.parametrize("raw", ["Sardor", "S1ardor Ormonov", "A", ""])
def test_normalize_full_name_rejects_invalid_values(raw: str) -> None:
    with pytest.raises(ValueError):
        normalize_full_name(raw)


@pytest.mark.parametrize("grade", [7, 8, 9, 10, 11, "9"])
def test_parse_grade_accepts_valid_grades(grade: int | str) -> None:
    assert parse_grade(grade) in {7, 8, 9, 10, 11}


@pytest.mark.parametrize("grade", [6, 12, 0, "abc"])
def test_parse_grade_rejects_invalid_grades(grade: int | str) -> None:
    with pytest.raises(ValueError):
        parse_grade(grade)


def test_telegram_display_name_fallbacks() -> None:
    assert telegram_display_name("Sardor", "Ormonov", "sardor", 1) == "Sardor Ormonov"
    assert telegram_display_name(None, None, "sardor", 1) == "@sardor"
    assert telegram_display_name(None, None, None, 1) == "Foydalanuvchi 1"
