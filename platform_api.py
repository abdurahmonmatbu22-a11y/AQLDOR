"""Aqldor dizayn, reklama, media va boshqaruv endpointlari."""

from __future__ import annotations

import base64
import secrets
from datetime import datetime, timezone
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from academy.api import auth, platform
from academy.api.db import get_session
from academy.api.models import (
    AcademyAdminAction,
    AcademyMedia,
    AcademyUser,
    LessonAttempt,
)

public_router = APIRouter(prefix="/api", tags=["platform"])
admin_router = APIRouter(prefix="/api/admin", tags=["platform-admin"])


async def require_staff(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AcademyUser:
    user = await auth.get_user_for_session(session, request.cookies.get(auth.SESSION_COOKIE))
    if user is None:
        raise HTTPException(status_code=401, detail="Kabinetga kirish kerak.")
    if user.role not in {"admin", "superadmin", "teacher"}:
        raise HTTPException(status_code=403, detail="Bu bo‘lim faqat xodimlar uchun.")
    return user


async def require_platform_admin(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AcademyUser:
    user = await require_staff(request, session)
    if user.role not in {"admin", "superadmin"}:
        raise HTTPException(status_code=403, detail="Bu amal faqat administrator uchun.")
    return user


async def audit(session: AsyncSession, admin: AcademyUser, action: str, detail: dict[str, Any] | None = None) -> None:
    session.add(AcademyAdminAction(admin_id=admin.id, action=action, detail=detail or {}))
    await session.commit()


class DesignRequest(BaseModel):
    navy: str = "#132238"
    mint: str = "#4ce093"
    green: str = "#159a58"
    purple: str = "#7c3aed"
    bg: str = "#f5f9f7"
    card: str = "#ffffff"
    radius: int = 20
    font: str = "Inter"
    background_type: str = "gradient"
    background_image: str | None = None


class AdRequest(BaseModel):
    enabled: bool = False
    tag: str = "AQLDOR • E’LON"
    title: str = ""
    text: str = ""
    button_text: str = ""
    button_url: str = ""
    image_key: str | None = None
    video_key: str | None = None


class CompanyRequest(BaseModel):
    title: str = ""
    founder: str = ""
    director: str = ""
    manager: str = ""
    admin_name: str = ""
    admin_title: str = ""
    about: str = ""
    team: str = ""
    partners: str = ""
    phone: str = ""
    email: str = ""
    bot: str = ""
    terms: str = ""


class MediaRequest(BaseModel):
    data_url: str = Field(min_length=20)


class SubjectRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str = Field(default="", max_length=500)
    icon: str = Field(default="📚", max_length=12)
    accent: str = "#7c3aed"
    soft: str = "#f3eeff"
    slug: str | None = None


class BookRequest(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    price: int = Field(ge=0, le=100_000_000)
    desc: str = Field(default="", max_length=500)
    emoji: str = Field(default="📘", max_length=12)
    color: str = "purple"
    slug: str | None = None


class RawModule(BaseModel):
    name: str = "Modul"
    minutes: int = 20
    raw: str = ""


class TestPreviewRequest(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    section: str = Field(default="Testlar", max_length=100)
    subject_slug: str = Field(default="", max_length=80)
    modules: list[RawModule] = Field(min_length=1, max_length=4)


class TestRequest(BaseModel):
    id: str | None = None
    name: str = Field(min_length=2, max_length=160)
    section: str = Field(default="Testlar", max_length=100)
    subject_slug: str = Field(default="", max_length=80)
    status: str = "pending"
    hidden: bool = False
    modules: list[dict[str, Any]] = Field(min_length=1, max_length=4)


class TestStatusRequest(BaseModel):
    status: str | None = Field(default=None, pattern="^(pending|approved|rejected)$")
    hidden: bool | None = None


class UserUpdateRequest(BaseModel):
    role: str | None = Field(default=None, pattern="^(student|teacher|admin)$")
    is_blocked: bool | None = None


class TestSubmitRequest(BaseModel):
    answers: list[list[int]] = Field(min_length=1, max_length=4)


@public_router.get("/platform")
async def get_public_platform(session: Annotated[AsyncSession, Depends(get_session)]) -> dict[str, Any]:
    state = await platform.load_state(session)
    return platform.public_platform(state)


@public_router.get("/media/{key}")
async def get_media(key: str, session: Annotated[AsyncSession, Depends(get_session)]) -> Response:
    if not key or len(key) > 80:
        raise HTTPException(status_code=404, detail="Media topilmadi.")
    media = await session.get(AcademyMedia, key)
    if media is None:
        raise HTTPException(status_code=404, detail="Media topilmadi.")
    return Response(
        content=base64.b64decode(media.data),
        media_type=media.mime,
        headers={"Cache-Control": "public, max-age=86400", "X-Content-Type-Options": "nosniff"},
    )


@admin_router.get("/platform")
async def admin_platform(
    session: Annotated[AsyncSession, Depends(get_session)],
    _admin: Annotated[AcademyUser, Depends(require_platform_admin)],
) -> dict[str, Any]:
    state = await platform.load_state(session)
    return {"state": state, "role": _admin.role}


@admin_router.put("/design")
async def update_design(
    payload: DesignRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    admin: Annotated[AcademyUser, Depends(require_platform_admin)],
) -> dict[str, Any]:
    state = await platform.load_state(session)
    try:
        state["design"] = platform.validate_design(payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    await platform.save_state(session, state)
    await audit(session, admin, "design.update", {"design": state["design"]})
    return {"design": state["design"]}


@admin_router.put("/ad")
async def update_ad(
    payload: AdRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    admin: Annotated[AcademyUser, Depends(require_platform_admin)],
) -> dict[str, Any]:
    state = await platform.load_state(session)
    try:
        state["ad"] = platform.validate_ad(payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    await platform.save_state(session, state)
    await audit(session, admin, "ad.update", {"enabled": state["ad"]["enabled"]})
    return {"ad": state["ad"]}


@admin_router.put("/company")
async def update_company(
    payload: CompanyRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    admin: Annotated[AcademyUser, Depends(require_platform_admin)],
) -> dict[str, Any]:
    state = await platform.load_state(session)
    state["company"] = platform.validate_company(payload.model_dump())
    await platform.save_state(session, state)
    await audit(session, admin, "company.update")
    return {"company": state["company"]}


@admin_router.post("/media")
async def upload_media(
    payload: MediaRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    admin: Annotated[AcademyUser, Depends(require_platform_admin)],
) -> dict[str, str]:
    try:
        if payload.data_url.startswith("data:video/"):
            mime, encoded = platform.decode_data_url(payload.data_url, ("video/",), 20 * 1024 * 1024)
        else:
            mime, encoded = platform.decode_data_url(payload.data_url, ("image/",), 5 * 1024 * 1024)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if mime == "image/svg+xml":
        raise HTTPException(status_code=422, detail="SVG o‘rniga PNG, JPG yoki WEBP ishlating.")
    key = f"media-{secrets.token_hex(12)}"
    session.add(AcademyMedia(key=key, mime=mime, data=encoded, created_by=admin.id))
    await session.commit()
    await audit(session, admin, "media.upload", {"key": key, "mime": mime})
    return {"key": key, "url": f"/api/media/{key}"}


@admin_router.delete("/media/{key}")
async def delete_media(
    key: str,
    session: Annotated[AsyncSession, Depends(get_session)],
    admin: Annotated[AcademyUser, Depends(require_platform_admin)],
) -> dict[str, str]:
    await session.execute(delete(AcademyMedia).where(AcademyMedia.key == key))
    await session.commit()
    await audit(session, admin, "media.delete", {"key": key})
    return {"status": "deleted"}


@admin_router.post("/subjects", status_code=201)
async def create_subject(
    payload: SubjectRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    admin: Annotated[AcademyUser, Depends(require_platform_admin)],
) -> dict[str, Any]:
    state = await platform.load_state(session)
    try:
        subject = platform.validate_subject(payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    builtin = {item["slug"] for item in platform.content.load_content()["subjects"]}
    if subject["slug"] in builtin or any(item["slug"] == subject["slug"] for item in state["custom_subjects"]):
        raise HTTPException(status_code=409, detail="Bu slug band.")
    state["custom_subjects"].append(subject)
    await platform.save_state(session, state)
    await audit(session, admin, "subject.create", {"slug": subject["slug"]})
    return subject


@admin_router.delete("/subjects/{slug}")
async def delete_subject(
    slug: str,
    session: Annotated[AsyncSession, Depends(get_session)],
    admin: Annotated[AcademyUser, Depends(require_platform_admin)],
) -> dict[str, str]:
    state = await platform.load_state(session)
    state["custom_subjects"] = [item for item in state["custom_subjects"] if item["slug"] != slug]
    state["custom_tests"] = [item for item in state["custom_tests"] if item.get("subject_slug") != slug]
    await platform.save_state(session, state)
    await audit(session, admin, "subject.delete", {"slug": slug})
    return {"status": "deleted"}


@admin_router.post("/books", status_code=201)
async def create_book(
    payload: BookRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    admin: Annotated[AcademyUser, Depends(require_platform_admin)],
) -> dict[str, Any]:
    state = await platform.load_state(session)
    try:
        book = platform.validate_book(payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    builtin = {item["slug"] for item in platform.content.load_content()["books"]}
    if book["slug"] in builtin or any(item["slug"] == book["slug"] for item in state["custom_books"]):
        raise HTTPException(status_code=409, detail="Bu slug band.")
    state["custom_books"].append(book)
    await platform.save_state(session, state)
    await audit(session, admin, "book.create", {"slug": book["slug"]})
    return book


@admin_router.delete("/books/{slug}")
async def delete_book(
    slug: str,
    session: Annotated[AsyncSession, Depends(get_session)],
    admin: Annotated[AcademyUser, Depends(require_platform_admin)],
) -> dict[str, str]:
    state = await platform.load_state(session)
    state["custom_books"] = [item for item in state["custom_books"] if item["slug"] != slug]
    await platform.save_state(session, state)
    await audit(session, admin, "book.delete", {"slug": slug})
    return {"status": "deleted"}


@admin_router.post("/tests/preview")
async def preview_test(
    payload: TestPreviewRequest,
    _staff: Annotated[AcademyUser, Depends(require_staff)],
) -> dict[str, Any]:
    modules = []
    errors = []
    for index, module in enumerate(payload.modules, start=1):
        questions, module_errors = platform.parse_plus_format(module.raw, f"{index}-modul")
        errors.extend(module_errors)
        modules.append({
            "name": module.name or f"{index}-modul",
            "minutes": max(1, min(180, module.minutes)),
            "questions": questions,
        })
    if errors:
        return {"valid": False, "errors": errors[:30], "modules": modules}
    test = platform.validate_test({
        "name": payload.name,
        "section": payload.section,
        "subject_slug": payload.subject_slug,
        "status": "approved" if _staff.role in {"admin", "superadmin"} else "pending",
        "modules": modules,
    })
    return {"valid": True, "errors": [], "test": test}


@admin_router.post("/tests", status_code=201)
async def create_test(
    payload: TestRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    staff: Annotated[AcademyUser, Depends(require_staff)],
) -> dict[str, Any]:
    state = await platform.load_state(session)
    status = "approved" if staff.role in {"admin", "superadmin"} else "pending"
    try:
        test = platform.validate_test(payload.model_dump(), status=status)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if any(item["id"] == test["id"] for item in state["custom_tests"]):
        raise HTTPException(status_code=409, detail="Bu test ID band.")
    test["created_by"] = staff.id
    test["created_at"] = datetime.now(timezone.utc).isoformat()
    state["custom_tests"].insert(0, test)
    await platform.save_state(session, state)
    await audit(session, staff, "test.create", {"id": test["id"], "status": status})
    return test


@admin_router.get("/tests")
async def list_tests(
    session: Annotated[AsyncSession, Depends(get_session)],
    _staff: Annotated[AcademyUser, Depends(require_staff)],
) -> dict[str, Any]:
    state = await platform.load_state(session)
    return {"items": state["custom_tests"], "role": _staff.role}


@admin_router.patch("/tests/{test_id}")
async def update_test(
    test_id: str,
    payload: TestStatusRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    admin: Annotated[AcademyUser, Depends(require_platform_admin)],
) -> dict[str, Any]:
    state = await platform.load_state(session)
    test = next((item for item in state["custom_tests"] if item["id"] == test_id), None)
    if test is None:
        raise HTTPException(status_code=404, detail="Test topilmadi.")
    if payload.status is not None:
        test["status"] = payload.status
    if payload.hidden is not None:
        test["hidden"] = payload.hidden
    await platform.save_state(session, state)
    await audit(session, admin, "test.update", {"id": test_id, "status": test["status"], "hidden": test["hidden"]})
    return test


@admin_router.delete("/tests/{test_id}")
async def delete_test(
    test_id: str,
    session: Annotated[AsyncSession, Depends(get_session)],
    admin: Annotated[AcademyUser, Depends(require_platform_admin)],
) -> dict[str, str]:
    state = await platform.load_state(session)
    state["custom_tests"] = [item for item in state["custom_tests"] if item["id"] != test_id]
    await platform.save_state(session, state)
    await audit(session, admin, "test.delete", {"id": test_id})
    return {"status": "deleted"}


@admin_router.patch("/users/{user_id}")
async def update_user(
    user_id: int,
    payload: UserUpdateRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    admin: Annotated[AcademyUser, Depends(require_platform_admin)],
) -> dict[str, Any]:
    user = await session.get(AcademyUser, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Foydalanuvchi topilmadi.")
    if user.id == admin.id and (payload.role == "student" or payload.is_blocked):
        raise HTTPException(status_code=422, detail="O‘zingizning admin huquqingizni olib tashlay olmaysiz.")
    if user.role == "superadmin" and admin.role != "superadmin":
        raise HTTPException(status_code=403, detail="Superadminni o‘zgartirish mumkin emas.")
    if payload.role is not None:
        user.role = payload.role
    if payload.is_blocked is not None:
        user.is_blocked = payload.is_blocked
        if payload.is_blocked:
            from academy.api.models import WebSession

            sessions = (await session.execute(select(WebSession).where(WebSession.user_id == user.id, WebSession.revoked_at.is_(None)))).scalars().all()
            for web_session in sessions:
                web_session.revoked_at = datetime.now(timezone.utc)
    user.updated_at = datetime.now(timezone.utc)
    await session.commit()
    await audit(session, admin, "user.update", {"user_id": user_id, "role": user.role, "blocked": user.is_blocked})
    return {"id": user.id, "role": user.role, "is_blocked": user.is_blocked}


@admin_router.get("/actions")
async def list_actions(
    session: Annotated[AsyncSession, Depends(get_session)],
    _admin: Annotated[AcademyUser, Depends(require_platform_admin)],
) -> dict[str, Any]:
    rows = (await session.execute(select(AcademyAdminAction).order_by(AcademyAdminAction.created_at.desc()).limit(100))).scalars().all()
    return {"items": [{"id": row.id, "action": row.action, "detail": row.detail, "created_at": row.created_at.isoformat()} for row in rows]}


@public_router.post("/tests/{test_id}/submit")
async def submit_custom_test(
    test_id: str,
    payload: TestSubmitRequest,
    request: Request,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict[str, Any]:
    user = await auth.get_user_for_session(session, request.cookies.get(auth.SESSION_COOKIE))
    if user is None:
        raise HTTPException(status_code=401, detail="Natijani saqlash uchun Telegram botdan kirish kerak.")
    state = await platform.load_state(session)
    test = next(
        (item for item in state["custom_tests"] if item["id"] == test_id and item.get("status") == "approved" and not item.get("hidden")),
        None,
    )
    if test is None:
        raise HTTPException(status_code=404, detail="Test topilmadi.")
    modules = test["modules"]
    if len(payload.answers) != len(modules):
        raise HTTPException(status_code=422, detail="Modullar soni mos emas.")
    results: list[list[bool]] = []
    correct_answers: list[list[int]] = []
    flat_results: list[bool] = []
    total = 0
    correct = 0
    module_summary = []
    for module, answers in zip(modules, payload.answers):
        questions = module["questions"]
        if len(answers) != len(questions):
            raise HTTPException(status_code=422, detail="Har bir moduldagi barcha savollarga javob bering.")
        if any(answer < -1 or answer >= len(question["options"]) for answer, question in zip(answers, questions)):
            raise HTTPException(status_code=422, detail="Javob varianti noto‘g‘ri.")
        module_results = [answer == question["answer"] for answer, question in zip(answers, questions)]
        module_correct = [question["answer"] for question in questions]
        results.append(module_results)
        correct_answers.append(module_correct)
        flat_results.extend(module_results)
        module_correct_count = sum(module_results)
        module_summary.append({"name": module["name"], "correct": module_correct_count, "total": len(questions)})
        correct += module_correct_count
        total += len(questions)
    percentage = round(correct / total * 100) if total else 0
    section = test.get("section", "")
    multiplier = 16 if section == "Real Test Exam" else 8 if section in {"SAT Math", "SAT Vocabulary"} else None
    session.add(
        LessonAttempt(
            user_id=user.id,
            lesson_slug=f"test-{test_id}",
            score=correct,
            total=total,
            answers=[answer for module in payload.answers for answer in module],
        )
    )
    await session.commit()
    return {
        "test_id": test_id,
        "name": test["name"],
        "correct": correct,
        "total": total,
        "percentage": percentage,
        "score": round(percentage * multiplier) if multiplier else None,
        "multiplier": multiplier,
        "passed": percentage >= 65,
        "results": results,
        "correct_answers": correct_answers,
        "module_summary": module_summary,
        "flat_results": flat_results,
    }
