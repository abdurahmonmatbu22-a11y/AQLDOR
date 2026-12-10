"""Aqldor o‘quv progressi, mastery va buyurtma endpointlari."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from academy.api import auth, content, platform
from academy.api.db import get_session
from academy.api.models import AcademyOrder, AcademyUser, LessonAttempt, LessonProgress

router = APIRouter(prefix="/api", tags=["learning"])


async def current_user(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AcademyUser:
    user = await auth.get_user_for_session(session, request.cookies.get(auth.SESSION_COOKIE))
    if user is None:
        raise HTTPException(status_code=401, detail="Kabinetga kirish kerak.")
    return user


class AttemptRequest(BaseModel):
    answers: list[int] = Field(min_length=1, max_length=5)


class OrderRequest(BaseModel):
    item_type: str = Field(pattern="^(book|course)$")
    item_slug: str = Field(min_length=2, max_length=100)
    phone: str | None = Field(default=None, max_length=32)
    note: str | None = Field(default=None, max_length=500)


class ExamSubmitRequest(BaseModel):
    module_id: int = Field(default=0, ge=0, le=4)
    answers: list[int] = Field(min_length=1, max_length=20)


@router.get("/catalog")
async def catalog() -> dict[str, Any]:
    return content.get_catalog()


@router.get("/lessons/{slug}")
async def lesson(slug: str) -> dict[str, Any]:
    item = content.get_lesson(slug)
    if item is None:
        raise HTTPException(status_code=404, detail="Dars topilmadi.")
    return item


@router.post("/lessons/{slug}/attempt")
async def submit_attempt(
    slug: str,
    payload: AttemptRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[AcademyUser, Depends(current_user)],
) -> dict[str, Any]:
    lesson_data = content.get_lesson(slug, include_answers=True)
    if lesson_data is None:
        raise HTTPException(status_code=404, detail="Dars topilmadi.")
    questions = lesson_data["quiz"]
    if len(payload.answers) != len(questions):
        raise HTTPException(status_code=422, detail="Barcha savollarga javob bering.")
    if any(answer < 0 or answer >= len(question["o"]) for answer, question in zip(payload.answers, questions)):
        raise HTTPException(status_code=422, detail="Javob varianti noto‘g‘ri.")

    results = [answer == question["c"] for answer, question in zip(payload.answers, questions)]
    correct = sum(results)
    total = len(questions)
    passed = correct / total >= 0.8
    now = datetime.now(timezone.utc)

    async with session.begin():
        session.add(
            LessonAttempt(
                user_id=user.id,
                lesson_slug=slug,
                score=correct,
                total=total,
                answers=payload.answers,
                created_at=now,
            )
        )
        await session.execute(
            pg_insert(LessonProgress)
            .values(
                user_id=user.id,
                lesson_slug=slug,
                best_score=correct,
                attempts=1,
                completed=passed,
                updated_at=now,
            )
            .on_conflict_do_update(
                index_elements=[LessonProgress.user_id, LessonProgress.lesson_slug],
                set_={
                    "best_score": func.greatest(LessonProgress.best_score, correct),
                    "attempts": LessonProgress.attempts + 1,
                    "completed": or_(LessonProgress.completed, passed),
                    "updated_at": now,
                },
            )
        )

    return {
        "lesson_slug": slug,
        "correct": correct,
        "total": total,
        "passed": passed,
        "mastery": round(correct / total * 100),
        "results": results,
        "correct_answers": [question["c"] for question in questions],
        "solutions": [question["solution"] for question in questions],
    }


@router.get("/progress")
async def progress(
    session: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[AcademyUser, Depends(current_user)],
) -> dict[str, Any]:
    rows = (
        await session.execute(
            select(LessonProgress).where(LessonProgress.user_id == user.id).order_by(LessonProgress.updated_at.desc())
        )
    ).scalars().all()
    totals = {item["slug"]: len(item["quiz"]) for item in content.load_content()["lessons"]}
    items = [
        {
            "lesson_slug": row.lesson_slug,
            "best_score": row.best_score,
            "total": totals.get(row.lesson_slug, 5),
            "attempts": row.attempts,
            "completed": row.completed,
            "mastery": round(row.best_score / max(totals.get(row.lesson_slug, 5), 1) * 100),
            "updated_at": row.updated_at.isoformat(),
        }
        for row in rows
    ]

    day_rows = (
        await session.execute(
            select(func.date(LessonAttempt.created_at))
            .where(LessonAttempt.user_id == user.id)
            .distinct()
        )
    ).scalars().all()
    days = set(day_rows)
    today = datetime.now(timezone.utc).date()
    cursor = today if today in days else today - timedelta(days=1)
    streak = 0
    while cursor in days:
        streak += 1
        cursor -= timedelta(days=1)

    recent = (
        await session.execute(
            select(LessonAttempt)
            .where(LessonAttempt.user_id == user.id)
            .order_by(LessonAttempt.created_at.desc())
            .limit(8)
        )
    ).scalars().all()

    return {
        "items": items,
        "summary": {
            "completed": sum(1 for item in items if item["completed"]),
            "total_lessons": len(totals),
            "average_mastery": round(sum(item["mastery"] for item in items) / len(items)) if items else 0,
            "streak": streak,
            "attempts": sum(item["attempts"] for item in items),
        },
        "recent": [
            {
                "lesson_slug": row.lesson_slug,
                "score": row.score,
                "total": row.total,
                "created_at": row.created_at.isoformat(),
            }
            for row in recent
        ],
    }


@router.post("/exam/submit")
async def submit_exam(
    payload: ExamSubmitRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[AcademyUser, Depends(current_user)],
) -> dict[str, Any]:
    exam = content.get_exam()
    questions = [item for item in exam["questions"] if payload.module_id == 0 or item["m"] == payload.module_id]
    if not questions:
        raise HTTPException(status_code=404, detail="Imtihon moduli topilmadi.")
    if len(payload.answers) != len(questions):
        raise HTTPException(status_code=422, detail="Barcha savollarga javob bering.")
    if any(answer < -1 or answer >= len(question["o"]) for answer, question in zip(payload.answers, questions)):
        raise HTTPException(status_code=422, detail="Javob varianti noto‘g‘ri.")

    results = [answer == question["c"] for answer, question in zip(payload.answers, questions)]
    correct = sum(results)
    total = len(questions)
    percentage = round(correct / total * 100)
    session.add(
        LessonAttempt(
            user_id=user.id,
            lesson_slug=f"exam-{payload.module_id or 'full'}",
            score=correct,
            total=total,
            answers=payload.answers,
        )
    )
    await session.commit()
    return {
        "correct": correct,
        "total": total,
        "percentage": percentage,
        "score": round(correct / total * 1600),
        "passed": percentage >= 65,
        "results": results,
        "correct_answers": [question["c"] for question in questions],
    }


@router.post("/orders", status_code=201)
async def create_order(
    payload: OrderRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[AcademyUser, Depends(current_user)],
) -> dict[str, Any]:
    catalog = content.load_content()
    if payload.item_type == "book":
        state = await platform.load_state(session)
        collection = list(catalog["books"]) + list(state.get("custom_books", []))
    else:
        collection = catalog["courses"]
    item = next((entry for entry in collection if entry["slug"] == payload.item_slug), None)
    if item is None:
        raise HTTPException(status_code=404, detail="Mahsulot topilmadi.")
    if payload.item_type == "course" and item.get("isFree"):
        raise HTTPException(status_code=422, detail="Bu kurs bepul va buyurtma talab qilmaydi.")

    order = AcademyOrder(
        user_id=user.id,
        item_type=payload.item_type,
        item_slug=payload.item_slug,
        item_title=item["title"],
        amount=int(item["price"]),
        phone=payload.phone or user.phone,
        note=payload.note,
    )
    session.add(order)
    await session.commit()
    await session.refresh(order)
    return {
        "id": order.id,
        "item_title": order.item_title,
        "amount": order.amount,
        "status": order.status,
        "message": "Buyurtmangiz qabul qilindi. Admin tasdiqlagach siz bilan bog‘lanadi.",
    }


@router.get("/orders")
async def orders(
    session: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[AcademyUser, Depends(current_user)],
) -> dict[str, Any]:
    rows = (
        await session.execute(
            select(AcademyOrder).where(AcademyOrder.user_id == user.id).order_by(AcademyOrder.created_at.desc())
        )
    ).scalars().all()
    return {
        "items": [
            {
                "id": row.id,
                "item_title": row.item_title,
                "amount": row.amount,
                "status": row.status,
                "created_at": row.created_at.isoformat(),
            }
            for row in rows
        ]
    }
