"""Telegram orqali bir martalik web login va DB-backed session."""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from academy.api.config import AcademySettings
from academy.api.db import SessionLocal
from academy.api.models import AcademyUser, WebLoginToken, WebSession
from bot.utils.validation import normalize_phone

SESSION_COOKIE = "ziyona_session"


class AuthenticationError(ValueError):
    """Kirish yoki session haqida xato."""


def token_digest(raw_token: str) -> str:
    """Xom tokenni bazada saqlamaymiz, faqat SHA-256 digestini yozamiz."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


async def telegram_link(
    settings: AcademySettings,
    *,
    telegram_id: int,
    full_name: str,
    phone: str | None,
) -> str:
    """Telegram hisobini birlashtiradi va bir martalik sayt havolasini beradi."""
    normalized_phone = normalize_phone(phone) if phone else None
    now = datetime.now(timezone.utc)
    raw_token = secrets.token_urlsafe(32)
    async with SessionLocal() as session:
        async with session.begin():
            user_id = (
                await session.execute(
                    pg_insert(AcademyUser)
                    .values(
                        telegram_id=telegram_id,
                        full_name=full_name.strip(),
                        phone=normalized_phone,
                    )
                    .on_conflict_do_update(
                        index_elements=[AcademyUser.telegram_id],
                        set_={
                            "full_name": full_name.strip(),
                            "phone": normalized_phone,
                            "updated_at": now,
                        },
                    )
                    .returning(AcademyUser.id)
                )
            ).scalar_one()
            await session.execute(
                delete(WebLoginToken).where(
                    WebLoginToken.expires_at < now - timedelta(days=1)
                )
            )
            session.add(
                WebLoginToken(
                    token_hash=token_digest(raw_token),
                    user_id=user_id,
                    expires_at=now + timedelta(seconds=settings.academy_login_ttl_seconds),
                )
            )
    return (
        f"{settings.academy_web_public_url.rstrip('/')}/auth/telegram"
        f"?token={raw_token}"
    )


async def exchange_login_token(settings: AcademySettings, raw_token: str) -> str:
    """Tokenni atomik ishlatib, yangi session tokenini qaytaradi."""
    now = datetime.now(timezone.utc)
    digest = token_digest(raw_token)
    async with SessionLocal() as session:
        async with session.begin():
            row = (
                await session.execute(
                    update(WebLoginToken)
                    .where(
                        WebLoginToken.token_hash == digest,
                        WebLoginToken.used_at.is_(None),
                        WebLoginToken.expires_at > now,
                    )
                    .values(used_at=now)
                    .returning(WebLoginToken.user_id)
                )
            ).scalar_one_or_none()
            if row is None:
                raise AuthenticationError(
                    "Kirish havolasi yaroqsiz, muddati o‘tgan yoki allaqachon ishlatilgan."
                )
            blocked = await session.scalar(
                select(AcademyUser.is_blocked).where(AcademyUser.id == row)
            )
            if blocked:
                raise AuthenticationError("Hisobingiz bloklangan. Admin bilan bog‘laning.")

            raw_session = secrets.token_urlsafe(48)
            session.add(
                WebSession(
                    token_hash=token_digest(raw_session),
                    user_id=row,
                    expires_at=now + timedelta(days=settings.academy_session_ttl_days),
                    last_seen_at=now,
                )
            )
            await session.execute(
                update(AcademyUser)
                .where(AcademyUser.id == row)
                .values(last_login_at=now, updated_at=now)
            )
    return raw_session


async def get_user_for_session(session: AsyncSession, raw_session: str | None) -> AcademyUser | None:
    if not raw_session:
        return None
    now = datetime.now(timezone.utc)
    user = await session.scalar(
        select(AcademyUser)
        .join(WebSession, WebSession.user_id == AcademyUser.id)
        .where(
            WebSession.token_hash == token_digest(raw_session),
            WebSession.revoked_at.is_(None),
            WebSession.expires_at > now,
            AcademyUser.is_blocked.is_(False),
        )
    )
    if user is not None:
        await session.execute(
            update(WebSession)
            .where(WebSession.token_hash == token_digest(raw_session))
            .values(last_seen_at=now)
        )
        await session.commit()
    return user


async def revoke_session(raw_session: str | None) -> None:
    if not raw_session:
        return
    async with SessionLocal() as session:
        async with session.begin():
            await session.execute(
                update(WebSession)
                .where(
                    WebSession.token_hash == token_digest(raw_session),
                    WebSession.revoked_at.is_(None),
                )
                .values(revoked_at=datetime.now(timezone.utc))
            )
