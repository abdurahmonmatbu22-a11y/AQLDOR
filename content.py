"""Aqldor kurs, dars, imtihon va kutubxona kontenti."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

CONTENT_PATH = Path(__file__).resolve().parents[2] / "web" / "src" / "data" / "content.json"


@lru_cache(maxsize=1)
def load_content() -> dict[str, Any]:
    return json.loads(CONTENT_PATH.read_text(encoding="utf-8"))


def get_catalog() -> dict[str, Any]:
    content = load_content()
    return {"subjects": content["subjects"], "courses": content["courses"]}


def get_lesson(slug: str, *, include_answers: bool = False) -> dict[str, Any] | None:
    lesson = next((item for item in load_content()["lessons"] if item["slug"] == slug), None)
    if lesson is None or include_answers:
        return lesson
    public_lesson = dict(lesson)
    public_lesson["quiz"] = [
        {key: value for key, value in question.items() if key not in {"c", "solution"}}
        for question in lesson["quiz"]
    ]
    return public_lesson


def get_vocabulary() -> list[dict[str, str]]:
    return load_content()["vocabulary"]


def get_exam() -> dict[str, Any]:
    content = load_content()
    return {"modules": content["examModules"], "questions": content["examQuestions"]}


def get_books() -> list[dict[str, Any]]:
    return load_content()["books"]
