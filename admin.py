"""Aqldor admin va CRM endpointlari."""

from __future__ import annotations

import csv
import io
from datetime import datetime, timezone
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import Integer, cast, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from academy.api import auth
from academy.api.db import get_session
from academy.api.models import AcademyOrder, AcademyUser, LessonAttempt, LessonProgress

router = APIRouter(prefix="/api/admin", tags=["admin"])


async def require_admin(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AcademyUser:
    user = await auth.get_user_for_session(session, request.cookies.get(auth.SESSION_COOKIE))
    if user is None:
        raise HTTPException(status_code=401, detail="Kabinetga kirish kerak.")
    if user.role not in {"admin", "superadmin"}:
        raise HTTPException(status_code=403, detail="Bu bo‘lim faqat adminlar uchun.")
    return user


class OrderStatusRequest(BaseModel):
    status: str = Field(pattern="^(pending|confirmed|rejected|cancelled)$")


@router.get("/overview")
async def overview(
    session: Annotated[AsyncSession, Depends(get_session)],
    _admin: Annotated[AcademyUser, Depends(require_admin)],
) -> dict[str, Any]:
    total_users = await session.scalar(select(func.count()).select_from(AcademyUser))
    total_attempts = await session.scalar(select(func.count()).select_from(LessonAttempt))
    active_learners = await session.scalar(select(func.count(func.distinct(LessonAttempt.user_id))))
    completed_lessons = await session.scalar(
        select(func.count()).select_from(LessonProgress).where(LessonProgress.completed.is_(True))
    )
    total_orders = await session.scalar(select(func.count()).select_from(AcademyOrder))
    pending_orders = await session.scalar(
        select(func.count()).select_from(AcademyOrder).where(AcademyOrder.status == "pending")
    )
    confirmed_revenue = await session.scalar(
        select(func.coalesce(func.sum(AcademyOrder.amount), 0)).where(AcademyOrder.status == "confirmed")
    )
    return {
        "total_users": total_users or 0,
        "active_learners": active_learners or 0,
        "total_attempts": total_attempts or 0,
        "completed_lessons": completed_lessons or 0,
        "total_orders": total_orders or 0,
        "pending_orders": pending_orders or 0,
        "confirmed_revenue": int(confirmed_revenue or 0),
    }


@router.get("/users")
async def users(
    session: Annotated[AsyncSession, Depends(get_session)],
    _admin: Annotated[AcademyUser, Depends(require_admin)],
) -> dict[str, Any]:
    user_rows = (
        await session.execute(select(AcademyUser).order_by(AcademyUser.created_at.desc()).limit(300))
    ).scalars().all()
    attempt_rows = (
        await session.execute(
            select(
                LessonAttempt.user_id,
                func.count().label("attempts"),
                func.coalesce(func.sum(LessonAttempt.score), 0).label("correct"),
                func.coalesce(func.sum(LessonAttempt.total), 0).label("total"),
                func.max(LessonAttempt.created_at).label("last_attempt"),
            ).group_by(LessonAttempt.user_id)
        )
    ).all()
    progress_rows = (
        await session.execute(
            select(
                LessonProgress.user_id,
                func.count().label("lessons"),
                func.coalesce(func.sum(cast(LessonProgress.completed, Integer)), 0).label("completed"),
            ).group_by(LessonProgress.user_id)
        )
    ).all()
    attempts = {row.user_id: row for row in attempt_rows}
    progress = {row.user_id: row for row in progress_rows}
    items = []
    for user in user_rows:
        attempt = attempts.get(user.id)
        prog = progress.get(user.id)
        total = int(attempt.total) if attempt else 0
        correct = int(attempt.correct) if attempt else 0
        items.append({
            "id": user.id,
            "telegram_id": user.telegram_id,
            "full_name": user.full_name,
            "phone": user.phone,
            "role": user.role,
            "is_blocked": user.is_blocked,
            "created_at": user.created_at.isoformat(),
            "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None,
            "attempts": int(attempt.attempts) if attempt else 0,
            "completed": int(prog.completed) if prog else 0,
            "mastery": round(correct / total * 100) if total else 0,
            "last_attempt_at": attempt.last_attempt.isoformat() if attempt and attempt.last_attempt else None,
        })
    return {"items": items}


@router.get("/orders")
async def orders(
    session: Annotated[AsyncSession, Depends(get_session)],
    _admin: Annotated[AcademyUser, Depends(require_admin)],
) -> dict[str, Any]:
    rows = (
        await session.execute(
            select(AcademyOrder, AcademyUser.full_name, AcademyUser.telegram_id)
            .join(AcademyUser, AcademyUser.id == AcademyOrder.user_id)
            .order_by(AcademyOrder.created_at.desc())
            .limit(300)
        )
    ).all()
    return {
        "items": [
            {
                "id": order.id,
                "user_id": order.user_id,
                "full_name": full_name,
                "telegram_id": telegram_id,
                "item_title": order.item_title,
                "amount": order.amount,
                "status": order.status,
                "phone": order.phone,
                "note": order.note,
                "created_at": order.created_at.isoformat(),
            }
            for order, full_name, telegram_id in rows
        ]
    }


@router.post("/orders/{order_id}/status")
async def update_order_status(
    order_id: int,
    payload: OrderStatusRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    admin: Annotated[AcademyUser, Depends(require_admin)],
) -> dict[str, Any]:
    order = await session.get(AcademyOrder, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Buyurtma topilmadi.")
    order.status = payload.status
    order.updated_at = datetime.now(timezone.utc)
    await session.commit()
    return {"id": order.id, "status": order.status, "updated_by": admin.id}


@router.get("/export/users.csv")
async def export_users_csv(
    session: Annotated[AsyncSession, Depends(get_session)],
    _admin: Annotated[AcademyUser, Depends(require_admin)],
) -> Response:
    rows = (
        await session.execute(select(AcademyUser).order_by(AcademyUser.created_at.desc()))
    ).scalars().all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Telegram ID", "Ism", "Telefon", "Rol", "Holat", "Yaratilgan", "Oxirgi kirish"])
    for user in rows:
        writer.writerow([
            user.telegram_id,
            user.full_name,
            user.phone or "",
            user.role,
            "Bloklangan" if user.is_blocked else "Faol",
            user.created_at.isoformat(),
            user.last_login_at.isoformat() if user.last_login_at else "",
        ])
    return Response(
        content="\ufeff" + output.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=aqldor-users.csv"},
    )
