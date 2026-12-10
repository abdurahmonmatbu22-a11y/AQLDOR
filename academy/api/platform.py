"""Aqldor platformasi holati, xavfsiz kontent va test import xizmati."""

from __future__ import annotations

import base64
import binascii
import copy
import re
import secrets
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from academy.api import content
from academy.api.models import AcademySiteState

DEFAULT_STATE: dict[str, Any] = {
    "design": {
        "navy": "#132238",
        "mint": "#4ce093",
        "green": "#159a58",
        "purple": "#7c3aed",
        "bg": "#f5f9f7",
        "card": "#ffffff",
        "radius": 20,
        "font": "Inter",
        "background_type": "gradient",
        "background_image": None,
    },
    "ad": {
        "enabled": False,
        "tag": "AQLDOR • E’LON",
        "title": "",
        "text": "",
        "button_text": "",
        "button_url": "",
        "image_key": None,
        "video_key": None,
    },
    "company": {
        "title": "Aqldor ta’lim platformasi",
        "founder": "Ismoilov Abdurahmon",
        "director": "Ismoilov Abdurahmon",
        "manager": "—",
        "admin_name": "Ismoilov Abdurahmon",
        "admin_title": "Platforma administratori",
        "about": "Aqldor — zamonaviy onlayn ta’lim platformasi. SAT, matematika, ingliz va rus tilini bir tizimda o‘rganing.",
        "team": "Aqldor o‘qituvchilari jamoasi",
        "partners": "—",
        "phone": "+998 77 156 78 05",
        "email": "—",
        "bot": "Aqldor bot",
        "terms": "Har bir mavzuda kamida 4/5 to‘g‘ri javob mastery mezoni hisoblanadi.",
    },
    "custom_subjects": [],
    "custom_tests": [],
    "custom_books": [],
}

HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")
SAFE_URL = re.compile(r"^(https?://|/|#|tel:)")


def _merge_defaults(value: dict[str, Any] | None) -> dict[str, Any]:
    clean = copy.deepcopy(DEFAULT_STATE)
    if not isinstance(value, dict):
        return clean
    for key in ("design", "ad", "company"):
        if isinstance(value.get(key), dict):
            clean[key].update({k: v for k, v in value[key].items() if k in clean[key]})
    for key in ("custom_subjects", "custom_tests", "custom_books"):
        if isinstance(value.get(key), list):
            clean[key] = value[key]
    return clean


async def load_state(session: AsyncSession, *, create: bool = True) -> dict[str, Any]:
    row = await session.scalar(select(AcademySiteState).where(AcademySiteState.id == 1))
    if row is None:
        if not create:
            return copy.deepcopy(DEFAULT_STATE)
        await session.execute(
            pg_insert(AcademySiteState).values(id=1, data=DEFAULT_STATE).on_conflict_do_nothing(index_elements=[AcademySiteState.id])
        )
        await session.commit()
        row = await session.scalar(select(AcademySiteState).where(AcademySiteState.id == 1))
    return _merge_defaults(row.data if row else None)


async def save_state(session: AsyncSession, state: dict[str, Any]) -> None:
    now = datetime.now(timezone.utc)
    await session.execute(
        pg_insert(AcademySiteState)
        .values(id=1, data=state, updated_at=now)
        .on_conflict_do_update(index_elements=[AcademySiteState.id], set_={"data": state, "updated_at": now})
    )
    await session.commit()


def validate_design(value: dict[str, Any]) -> dict[str, Any]:
    design = _merge_defaults({"design": value})["design"]
    for key in ("navy", "mint", "green", "purple", "bg", "card"):
        if not isinstance(design[key], str) or not HEX_COLOR.fullmatch(design[key]):
            raise ValueError(f"{key} maydoni #RRGGBB ko‘rinishida bo‘lishi kerak.")
    design["radius"] = max(0, min(40, int(design.get("radius", 20))))
    design["font"] = str(design.get("font", "Inter"))[:60]
    design["background_type"] = design.get("background_type") if design.get("background_type") in {"gradient", "image", "solid"} else "gradient"
    image = design.get("background_image")
    design["background_image"] = image if isinstance(image, str) and re.fullmatch(r"[a-zA-Z0-9_-]{8,80}", image) else None
    if design["background_type"] == "image" and not design["background_image"]:
        design["background_type"] = "gradient"
    return design


def validate_ad(value: dict[str, Any]) -> dict[str, Any]:
    ad = _merge_defaults({"ad": value})["ad"]
    ad["enabled"] = bool(ad.get("enabled"))
    for key, limit in (("tag", 80), ("title", 160), ("text", 1200), ("button_text", 60), ("button_url", 500)):
        ad[key] = str(ad.get(key, "")).strip()[:limit]
    if ad["button_url"] and not SAFE_URL.match(ad["button_url"]):
        raise ValueError("Tugma havolasi http(s), / yoki # bilan boshlanishi kerak.")
    for key in ("image_key", "video_key"):
        media_key = ad.get(key)
        ad[key] = media_key if isinstance(media_key, str) and re.fullmatch(r"[a-zA-Z0-9_-]{8,80}", media_key) else None
    return ad


def validate_company(value: dict[str, Any]) -> dict[str, Any]:
    company = _merge_defaults({"company": value})["company"]
    for key in company:
        company[key] = str(company.get(key, "")).strip()[:1500]
    return company


def validate_subject(value: dict[str, Any]) -> dict[str, Any]:
    name = str(value.get("name", "")).strip()
    if not 2 <= len(name) <= 100:
        raise ValueError("Fan nomi 2–100 belgidan iborat bo‘lishi kerak.")
    desc = str(value.get("description", value.get("desc", ""))).strip()[:500]
    icon = str(value.get("icon", "📚")).strip()[:12] or "📚"
    accent = str(value.get("accent", "#7c3aed"))
    soft = str(value.get("soft", "#f3eeff"))
    if not HEX_COLOR.fullmatch(accent) or not HEX_COLOR.fullmatch(soft):
        raise ValueError("Ranglar #RRGGBB ko‘rinishida bo‘lishi kerak.")
    slug = str(value.get("slug", "")).strip()
    if not slug:
        slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:60] or f"fan-{secrets.token_hex(3)}"
    if not re.fullmatch(r"[a-z0-9-]{2,80}", slug):
        raise ValueError("Fan slug faqat kichik lotin harflari, raqamlar va defisdan iborat bo‘lishi kerak.")
    return {"slug": slug, "name": name, "description": desc, "icon": icon, "accent": accent, "soft": soft}


def validate_book(value: dict[str, Any]) -> dict[str, Any]:
    title = str(value.get("title", "")).strip()
    if not 2 <= len(title) <= 160:
        raise ValueError("Kitob nomi 2–160 belgidan iborat bo‘lishi kerak.")
    try:
        price = int(value.get("price", 0))
    except (TypeError, ValueError) as exc:
        raise ValueError("Narx butun son bo‘lishi kerak.") from exc
    if price < 0 or price > 100_000_000:
        raise ValueError("Narx noto‘g‘ri.")
    slug = str(value.get("slug", "")).strip()
    if not slug:
        slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:60] or f"kitob-{secrets.token_hex(3)}"
    if not re.fullmatch(r"[a-z0-9-]{2,80}", slug):
        raise ValueError("Kitob slug faqat kichik lotin harflari, raqamlar va defisdan iborat bo‘lishi kerak.")
    color = str(value.get("color", "purple"))
    if color not in {"purple", "green", "blue", "mint", "peach"}:
        color = "purple"
    return {
        "slug": slug,
        "title": title,
        "price": price,
        "desc": str(value.get("desc", "")).strip()[:500],
        "emoji": str(value.get("emoji", "📘")).strip()[:12] or "📘",
        "color": color,
    }


def parse_plus_format(raw: str, label: str = "Modul") -> tuple[list[dict[str, Any]], list[str]]:
    """+C) variant belgisidan serverda javob kalitini ajratadi."""
    lines = [line.strip() for line in str(raw or "").splitlines() if line.strip()]
    option_re = re.compile(r"^(\+)?\s*([A-Da-d])[)\.:\-]\s*(.+)$")
    questions: list[dict[str, Any]] = []
    errors: list[str] = []
    current: dict[str, Any] | None = None

    def flush() -> None:
        nonlocal current
        if current is None:
            return
        number = len(questions) + 1
        if not current["q"]:
            errors.append(f"{label} • Savol #{number}: matn topilmadi.")
        if len(current["options"]) < 2:
            errors.append(f"{label} • Savol #{number}: kamida 2 ta variant kerak.")
        if len(current["correct"]) != 1:
            errors.append(f"{label} • Savol #{number}: aynan bitta to‘g‘ri javobga «+» qo‘ying.")
        answer = current["correct"][0] if len(current["correct"]) == 1 else 0
        questions.append({
            "q": current["q"],
            "options": current["options"],
            "answer": answer,
            "explanation": current["explanation"] or "To‘g‘ri javob belgilangan variantga mos.",
        })
        current = None

    for line in lines:
        match = option_re.match(line)
        if match:
            if current is None:
                current = {"q": "", "options": [], "correct": [], "explanation": ""}
            if match.group(1) == "+":
                current["correct"].append(len(current["options"]))
            current["options"].append(match.group(3).strip())
            continue
        if line.lower().startswith(("izoh:", "explanation:")):
            if current is not None:
                current["explanation"] = line.split(":", 1)[1].strip()
            continue
        if current is not None and current["options"]:
            flush()
        if current is None:
            current = {"q": "", "options": [], "correct": [], "explanation": ""}
        cleaned = re.sub(r"^\d+[)\.:\-]\s*", "", line)
        current["q"] = (current["q"] + " " + cleaned).strip()
    flush()
    if not questions:
        errors.append(f"{label}: savollar kiritilmagan.")
    return questions, errors


def validate_test(value: dict[str, Any], *, status: str | None = None) -> dict[str, Any]:
    name = str(value.get("name", "")).strip()
    if not 2 <= len(name) <= 160:
        raise ValueError("Test nomi 2–160 belgidan iborat bo‘lishi kerak.")
    section = str(value.get("section", "Testlar")).strip()[:100] or "Testlar"
    raw_modules = value.get("modules", [])
    if not isinstance(raw_modules, list) or not 1 <= len(raw_modules) <= 4:
        raise ValueError("Testda 1–4 ta modul bo‘lishi kerak.")
    modules = []
    for index, raw_module in enumerate(raw_modules, start=1):
        if not isinstance(raw_module, dict):
            raise ValueError(f"{index}-modul formati noto‘g‘ri.")
        try:
            minutes = int(raw_module.get("minutes", 20))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{index}-modul vaqti noto‘g‘ri.") from exc
        raw_questions = raw_module.get("questions", [])
        if not isinstance(raw_questions, list) or not 1 <= len(raw_questions) <= 100:
            raise ValueError(f"{index}-modulda 1–100 ta savol bo‘lishi kerak.")
        questions = []
        for q_index, raw_question in enumerate(raw_questions, start=1):
            if not isinstance(raw_question, dict):
                raise ValueError(f"{index}-modul #{q_index} formati noto‘g‘ri.")
            q = str(raw_question.get("q", "")).strip()
            options = [str(option).strip() for option in raw_question.get("options", [])]
            if not q or len(options) < 2 or len(options) > 6 or any(not option for option in options):
                raise ValueError(f"{index}-modul #{q_index}: savol va 2–6 variant kerak.")
            try:
                answer = int(raw_question.get("answer", -1))
            except (TypeError, ValueError) as exc:
                raise ValueError(f"{index}-modul #{q_index}: javob kaliti noto‘g‘ri.") from exc
            if answer < 0 or answer >= len(options):
                raise ValueError(f"{index}-modul #{q_index}: javob kaliti variantlar doirasida emas.")
            questions.append({
                "q": q[:2000],
                "options": [option[:500] for option in options],
                "answer": answer,
                "explanation": str(raw_question.get("explanation", "")).strip()[:1500],
            })
        modules.append({
            "name": str(raw_module.get("name", f"{index}-modul")).strip()[:120],
            "minutes": max(1, min(180, minutes)),
            "questions": questions,
        })
    test_status = status or str(value.get("status", "pending"))
    if test_status not in {"pending", "approved", "rejected"}:
        test_status = "pending"
    subject_slug = str(value.get("subject_slug", "")).strip()[:80]
    return {
        "id": str(value.get("id", f"test-{secrets.token_hex(6)}"))[:80],
        "name": name,
        "section": section,
        "subject_slug": subject_slug,
        "status": test_status,
        "hidden": bool(value.get("hidden", False)),
        "total_questions": sum(len(module["questions"]) for module in modules),
        "total_minutes": sum(module["minutes"] for module in modules),
        "modules": modules,
    }


def public_test(test: dict[str, Any]) -> dict[str, Any]:
    clean = {key: copy.deepcopy(value) for key, value in test.items() if key not in {"modules"}}
    clean["modules"] = []
    for module in test.get("modules", []):
        clean["modules"].append({
            "name": module.get("name", "Modul"),
            "minutes": module.get("minutes", 20),
            "questions": [
                {"q": question["q"], "options": list(question["options"])}
                for question in module.get("questions", [])
            ],
        })
    total_questions = sum(len(module["questions"]) for module in clean["modules"])
    total_minutes = sum(int(module["minutes"]) for module in clean["modules"])
    clean["total_questions"] = total_questions
    clean["total_minutes"] = total_minutes
    return clean


def public_platform(state: dict[str, Any]) -> dict[str, Any]:
    static = content.load_content()
    tests = [public_test(item) for item in state.get("custom_tests", []) if item.get("status") == "approved" and not item.get("hidden")]
    books = list(static["books"]) + [item for item in state.get("custom_books", [])]
    subjects = list(static["subjects"]) + [
        {"slug": item["slug"], "title": item["name"], "emoji": item["icon"], "description": item["description"], "color": "purple", "accent": item["accent"], "soft": item["soft"], "custom": True}
        for item in state.get("custom_subjects", [])
    ]
    return {
        "design": state["design"],
        "ad": state["ad"],
        "company": state["company"],
        "subjects": subjects,
        "courses": static["courses"],
        "books": books,
        "tests": tests,
    }


def decode_data_url(value: str, allowed_prefixes: tuple[str, ...], max_bytes: int) -> tuple[str, str]:
    if not isinstance(value, str) or not value.startswith("data:") or "," not in value:
        raise ValueError("Fayl data URL ko‘rinishida bo‘lishi kerak.")
    header, encoded = value.split(",", 1)
    mime = header[5:].split(";", 1)[0].lower()
    if not mime.startswith(allowed_prefixes):
        raise ValueError("Fayl turi qo‘llab-quvvatlanmaydi.")
    try:
        raw = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError("Fayl kodlanmagan.") from exc
    if len(raw) > max_bytes:
        raise ValueError(f"Fayl hajmi {max_bytes // (1024 * 1024)} MB dan oshmasligi kerak.")
    return mime, base64.b64encode(raw).decode("ascii")
