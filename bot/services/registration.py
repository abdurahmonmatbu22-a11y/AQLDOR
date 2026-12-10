"""Ro'yxatdan o'tish biznes-logikasi.

Barcha holatlar PostgreSQL `user_fsm_states` jadvalida saqlanadi.
Bot qayta ishga tushsa ham foydalanuvchi o'sha qadamdan davom etadi.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from backend.config import get_settings
from backend.db.resilience import database_retry
from backend.db.models import (
    Course,
    Event,
    User,
    UserCourse,
    UserFsmState,
    UserSetting,
)
from backend.db.session import SessionLocal
from bot.states import RegistrationStatus, RegistrationStep
from bot.utils.validation import (
    normalize_full_name,
    normalize_phone,
    parse_grade,
)


settings = get_settings()


@dataclass(frozen=True)
class StateSnapshot:
    step: RegistrationStep
    data: dict[str, Any]
    expires_at: datetime


@dataclass(frozen=True)
class RegistrationContext:
    user_id: int
    telegram_id: int
    full_name: str
    phone: str | None
    grade: int | None
    step: RegistrationStep
    data: dict[str, Any] = field(default_factory=dict)
    status: RegistrationStatus = RegistrationStatus.STARTED


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _new_expiry() -> datetime:
    return _now() + timedelta(minutes=settings.registration_timeout_minutes)


def _is_registered(user: User) -> bool:
    return bool(user.phone and user.grade is not None)


def _step_from_raw(value: str) -> RegistrationStep:
    try:
        return RegistrationStep(value)
    except ValueError as exc:
        raise ValueError(f"Noma'lum ro'yxatdan o'tish holati: {value}") from exc


async def _get_or_create_user(
    session: AsyncSession,
    telegram_id: int,
    tg_full_name: str,
) -> User:
    # Parallel /start yoki bir vaqtda ikkita update bo'lsa ham unique xato
    # yuz bermasligi uchun PostgreSQL upsert ishlatiladi.
    user = (
        await session.execute(
            pg_insert(User)
            .values(
                telegram_id=telegram_id,
                full_name=tg_full_name,
                role="student",
                is_blocked=False,
                last_active_at=_now(),
            )
            .on_conflict_do_update(
                index_elements=[User.telegram_id],
                set_={"last_active_at": _now()},
            )
            .returning(User)
        )
    ).scalar_one()

    user_setting = await session.get(UserSetting, user.id)
    if user_setting is None:
        await session.execute(
            pg_insert(UserSetting)
            .values(user_id=user.id)
            .on_conflict_do_nothing()
        )
    return user


async def _get_state(
    session: AsyncSession,
    user_id: int,
    *,
    for_update: bool = False,
) -> UserFsmState | None:
    query = select(UserFsmState).where(UserFsmState.user_id == user_id)
    if for_update:
        query = query.with_for_update()
    return await session.scalar(query)


def _context_from_user(
    user: User,
    step: RegistrationStep,
    data: dict[str, Any],
    status: RegistrationStatus,
) -> RegistrationContext:
    return RegistrationContext(
        user_id=user.id,
        telegram_id=user.telegram_id,
        full_name=user.full_name,
        phone=user.phone,
        grade=user.grade,
        step=step,
        data=dict(data or {}),
        status=status,
    )


@database_retry
async def start_or_resume_registration(
    telegram_id: int,
    tg_full_name: str,
) -> RegistrationContext:
    """Ro'yxatdan o'tishni boshlaydi yoki davom etayotgan holatni qaytaradi."""
    async with SessionLocal() as session:
        async with session.begin():
            user = await _get_or_create_user(session, telegram_id, tg_full_name)
            if _is_registered(user):
                return _context_from_user(
                    user,
                    RegistrationStep.CONFIRM,
                    {
                        "full_name": user.full_name,
                        "phone": user.phone,
                        "grade": user.grade,
                    },
                    RegistrationStatus.ALREADY_REGISTERED,
                )

            state = await _get_state(session, user.id, for_update=True)
            now = _now()
            if state is not None and state.expires_at > now:
                session.add(
                    Event(
                        user_id=user.id,
                        event_type="registration_resumed",
                        payload={"step": state.state},
                    )
                )
                return _context_from_user(
                    user,
                    _step_from_raw(state.state),
                    state.data or {},
                    RegistrationStatus.RESUMED,
                )

            data: dict[str, Any] = {}
            if state is None:
                state = UserFsmState(
                    user_id=user.id,
                    state=RegistrationStep.NAME.value,
                    data=data,
                    expires_at=_new_expiry(),
                )
                session.add(state)
            else:
                state.state = RegistrationStep.NAME.value
                state.data = data
                state.expires_at = _new_expiry()

            session.add(
                Event(
                    user_id=user.id,
                    event_type="registration_started",
                    payload={"step": RegistrationStep.NAME.value},
                )
            )
            return _context_from_user(
                user,
                RegistrationStep.NAME,
                data,
                RegistrationStatus.STARTED,
            )


@database_retry
async def get_active_state(user_id: int) -> StateSnapshot | None:
    """Muddati o'tmagan holatni qaytaradi; muddati o'tgan bo'lsa o'chiradi."""
    async with SessionLocal() as session:
        async with session.begin():
            state = await _get_state(session, user_id, for_update=True)
            if state is None:
                return None
            if state.expires_at <= _now():
                await session.delete(state)
                return None
            return StateSnapshot(
                step=_step_from_raw(state.state),
                data=dict(state.data or {}),
                expires_at=state.expires_at,
            )


async def _save_step_data(
    user_id: int,
    expected_step: RegistrationStep,
    next_step: RegistrationStep,
    key: str,
    value: Any,
) -> StateSnapshot:
    async with SessionLocal() as session:
        async with session.begin():
            state = await _get_state(session, user_id, for_update=True)
            if state is None or state.expires_at <= _now():
                if state is not None:
                    await session.delete(state)
                raise TimeoutError("Ro'yxatdan o'tish muddati tugadi.")

            if _step_from_raw(state.state) != expected_step:
                raise ValueError("Ro'yxatdan o'tish qadmi mos emas.")

            data = dict(state.data or {})
            data[key] = value
            state.data = data
            state.state = next_step.value
            state.expires_at = _new_expiry()
            return StateSnapshot(next_step, data, state.expires_at)


@database_retry
async def save_full_name(user_id: int, full_name: str) -> StateSnapshot:
    normalized = normalize_full_name(full_name)
    return await _save_step_data(
        user_id,
        RegistrationStep.NAME,
        RegistrationStep.PHONE,
        "full_name",
        normalized,
    )


@database_retry
async def save_phone(
    user_id: int,
    phone: str,
    *,
    contact_verified: bool = False,
) -> StateSnapshot:
    """Telefonni saqlaydi; boshqa hisobga tegishli bo'lsa rad etadi."""
    normalized = normalize_phone(phone)
    async with SessionLocal() as session:
        async with session.begin():
            duplicate = await session.scalar(
                select(User.id).where(User.phone_normalized == normalized)
            )
            if duplicate is not None and duplicate != user_id:
                raise ValueError("Bu telefon raqam boshqa hisobda ro'yxatdan o'tgan.")

            state = await _get_state(session, user_id, for_update=True)
            if state is None or state.expires_at <= _now():
                if state is not None:
                    await session.delete(state)
                raise TimeoutError("Ro'yxatdan o'tish muddati tugadi.")
            if _step_from_raw(state.state) != RegistrationStep.PHONE:
                raise ValueError("Ro'yxatdan o'tish qadmi mos emas.")

            data = dict(state.data or {})
            data["phone"] = normalized
            data["phone_verified"] = contact_verified
            state.data = data
            state.state = RegistrationStep.GRADE.value
            state.expires_at = _new_expiry()
            return StateSnapshot(RegistrationStep.GRADE, data, state.expires_at)


@database_retry
async def save_grade(user_id: int, grade: str | int) -> StateSnapshot:
    parsed = parse_grade(grade)
    return await _save_step_data(
        user_id,
        RegistrationStep.GRADE,
        RegistrationStep.CONFIRM,
        "grade",
        parsed,
    )


@database_retry
async def go_back(user_id: int) -> tuple[RegistrationStatus, StateSnapshot | None]:
    """Oldingi qadamga qaytadi; birinchi qadamda ro'yxatdan o'tishni bekor qiladi."""
    async with SessionLocal() as session:
        async with session.begin():
            state = await _get_state(session, user_id, for_update=True)
            if state is None or state.expires_at <= _now():
                if state is not None:
                    await session.delete(state)
                return RegistrationStatus.CANCELLED, None

            current = _step_from_raw(state.state)
            if current == RegistrationStep.NAME:
                await session.delete(state)
                session.add(
                    Event(
                        user_id=user_id,
                        event_type="registration_cancelled",
                        payload={"from_step": current.value},
                    )
                )
                return RegistrationStatus.CANCELLED, None

            previous = {
                RegistrationStep.PHONE: RegistrationStep.NAME,
                RegistrationStep.GRADE: RegistrationStep.PHONE,
                RegistrationStep.CONFIRM: RegistrationStep.GRADE,
            }[current]
            state.state = previous.value
            state.expires_at = _new_expiry()
            return RegistrationStatus.RESUMED, StateSnapshot(
                previous, dict(state.data or {}), state.expires_at
            )


@database_retry
async def cancel_registration(user_id: int) -> None:
    async with SessionLocal() as session:
        async with session.begin():
            state = await _get_state(session, user_id, for_update=True)
            if state is not None:
                await session.delete(state)
            session.add(
                Event(
                    user_id=user_id,
                    event_type="registration_cancelled",
                    payload={"from_step": state.state if state else None},
                )
            )


@database_retry
async def confirm_registration(user_id: int) -> RegistrationContext:
    """Ro'yxatdan o'tishni yakunlaydi va foydalanuvchini bazaga yozadi."""
    async with SessionLocal() as session:
        async with session.begin():
            state = await _get_state(session, user_id, for_update=True)
            if state is None or state.expires_at <= _now():
                if state is not None:
                    await session.delete(state)
                raise TimeoutError("Ro'yxatdan o'tish muddati tugadi.")

            if _step_from_raw(state.state) != RegistrationStep.CONFIRM:
                raise ValueError("Ro'yxatdan o'tish hali yakunlanmagan.")

            data = dict(state.data or {})
            full_name = normalize_full_name(str(data.get("full_name", "")))
            phone = normalize_phone(str(data.get("phone", "")))
            grade = parse_grade(data.get("grade", ""))

            user = await session.scalar(
                select(User).where(User.id == user_id).with_for_update()
            )
            if user is None:
                raise ValueError("Foydalanuvchi topilmadi.")

            user.full_name = full_name
            user.phone = phone
            user.phone_normalized = phone
            if data.get("phone_verified"):
                user.phone_verified_at = _now()
            user.grade = grade
            user.last_active_at = _now()

            user_setting = await session.get(UserSetting, user_id)
            if user_setting is None:
                session.add(UserSetting(user_id=user_id))

            active_course_ids = list(
                await session.scalars(
                    select(Course.id).where(Course.is_active.is_(True))
                )
            )
            if active_course_ids:
                await session.execute(
                    pg_insert(UserCourse)
                    .values(
                        [
                            {"user_id": user_id, "course_id": course_id}
                            for course_id in active_course_ids
                        ]
                    )
                    .on_conflict_do_nothing()
                )

            await session.delete(state)
            session.add(
                Event(
                    user_id=user_id,
                    event_type="registration_completed",
                    payload={"grade": grade},
                )
            )
            return _context_from_user(
                user,
                RegistrationStep.CONFIRM,
                {"full_name": full_name, "phone": phone, "grade": grade},
                RegistrationStatus.COMPLETED,
            )


@database_retry
async def cleanup_expired_states() -> int:
    """Muddati o'tgan barcha ro'yxatdan o'tish holatlarini o'chiradi."""
    async with SessionLocal() as session:
        async with session.begin():
            result = await session.execute(
                delete(UserFsmState).where(UserFsmState.expires_at <= _now())
            )
            return int(result.rowcount or 0)


@database_retry
async def touch_user(user_id: int) -> None:
    """Foydalanuvchining oxirgi faolligini yangilaydi."""
    async with SessionLocal() as session:
        async with session.begin():
            await session.execute(
                update(User)
                .where(User.id == user_id)
                .values(last_active_at=_now())
            )


async def is_user_blocked(telegram_id: int) -> bool:
    async with SessionLocal() as session:
        user = await session.scalar(
            select(User.is_blocked).where(User.telegram_id == telegram_id)
        )
        return bool(user)
