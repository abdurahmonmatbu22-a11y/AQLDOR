"""Ro'yxatdan o'tish holatlari.

Holatlar aiogram xotirasida emas, PostgreSQL `user_fsm_states` jadvalida saqlanadi.
"""

from __future__ import annotations

from enum import Enum


class RegistrationStep(str, Enum):
    NAME = "await_name"
    PHONE = "await_phone"
    GRADE = "await_grade"
    CONFIRM = "await_confirm"


class RegistrationStatus(str, Enum):
    STARTED = "started"
    RESUMED = "resumed"
    ALREADY_REGISTERED = "already_registered"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
