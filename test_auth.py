"""Aqldor login, session va bot xavfsizligi integratsion testlari."""

from __future__ import annotations

import os
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

if os.getenv("TEST_DATABASE_URL"):
    os.environ["ACADEMY_DATABASE_URL"] = os.environ["TEST_DATABASE_URL"].replace(
        "postgresql://", "postgresql+asyncpg://"
    )

from academy.api import auth
from academy.api.config import get_settings
from academy.api.db import get_session
from academy.api.main import app
from academy.api.models import AcademyUser, WebLoginToken

@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch):
    admin_url = os.environ["TEST_DATABASE_URL"]
    db_name = f"ziyo_test_{uuid.uuid4().hex}"
    with psycopg.connect(admin_url, autocommit=True) as connection:
        connection.execute(f'CREATE DATABASE "{db_name}"')
    base, _, query = admin_url.partition("?")
    url = base.rsplit("/", 1)[0] + f"/{db_name}" + (f"?{query}" if query else "")
    with psycopg.connect(url, autocommit=True) as connection:
        for migration in sorted((Path(__file__).parents[1] / "migrations").glob("*.sql")):
            connection.execute(migration.read_text(encoding="utf-8"))

    engine = create_async_engine(url.replace("postgresql://", "postgresql+asyncpg://"))
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async def override_session():
        async with factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    monkeypatch.setattr(auth, "SessionLocal", factory)
    settings = get_settings()
    monkeypatch.setattr(settings, "academy_bot_api_key", "test-bot-key")
    monkeypatch.setattr(settings, "academy_web_public_url", "https://academy.test")
    monkeypatch.setattr(settings, "academy_login_ttl_seconds", 600)
    monkeypatch.setattr(settings, "academy_session_ttl_days", 7)
    monkeypatch.setattr(settings, "academy_cookie_secure", False)
    with TestClient(app) as test_client:
        yield test_client, factory, settings
        test_client.portal.call(engine.dispose)
    app.dependency_overrides.clear()

    with psycopg.connect(admin_url, autocommit=True) as connection:
        connection.execute(f'DROP DATABASE "{db_name}" WITH (FORCE)')


def test_health_and_internal_key(client) -> None:
    test_client, _, _ = client
    assert test_client.get("/healthz").json()["status"] == "ok"
    assert test_client.post("/internal/telegram/link", json={}).status_code == 401
    assert test_client.post("/internal/telegram/link", headers={"X-Bot-Key": "wrong"}, json={
        "telegram_id": 123, "full_name": "Test User", "phone": None,
    }).status_code == 401


def test_telegram_login_link_exchange_and_session(client) -> None:
    test_client, factory, _ = client
    payload = {"telegram_id": 990001, "full_name": "Ali Valiyev", "phone": "+998901234567"}
    first = test_client.post("/internal/telegram/link", headers={"X-Bot-Key": "test-bot-key"}, json=payload)
    assert first.status_code == 200
    url = first.json()["login_url"]
    assert url.startswith("https://academy.test/auth/telegram?token=")
    raw_token = url.split("token=", 1)[1]

    exchange = test_client.post("/api/auth/exchange", json={"token": raw_token})
    assert exchange.status_code == 200
    assert test_client.cookies.get(auth.SESSION_COOKIE)
    me = test_client.get("/api/me")
    assert me.status_code == 200
    assert me.json()["telegram_id"] == 990001
    assert me.json()["phone"] == "+998901234567"

    # Havolaning ikkinchi marta ishlatilishi va bazada xom token yo'qligi.
    assert test_client.post("/api/auth/exchange", json={"token": raw_token}).status_code == 401
    async def inspect():
        async with factory() as session:
            rows = (await session.execute(select(WebLoginToken.token_hash))).fetchall()
            assert all(row[0] != raw_token and len(row[0]) == 64 for row in rows)
    test_client.portal.call(inspect)

    assert test_client.post("/api/auth/logout").status_code == 200
    assert test_client.get("/api/me").status_code == 401


def test_expired_token_is_rejected(client) -> None:
    test_client, factory, _ = client
    payload = {"telegram_id": 990002, "full_name": "Madina Karimova", "phone": None}
    url = test_client.post("/internal/telegram/link", headers={"X-Bot-Key": "test-bot-key"}, json=payload).json()["login_url"]
    token = url.split("token=", 1)[1]
    async def expire():
        async with factory() as session:
            await session.execute(
                update(WebLoginToken).where(WebLoginToken.token_hash == auth.token_digest(token))
                .values(expires_at=datetime.now(timezone.utc) - timedelta(minutes=1))
            )
            await session.commit()
    test_client.portal.call(expire)
    assert test_client.post("/api/auth/exchange", json={"token": token}).status_code == 401


def test_bot_link_is_idempotent_for_same_telegram_user(client) -> None:
    test_client, _, _ = client
    payload = {"telegram_id": 990003, "full_name": "Sardor Oromov", "phone": None}
    urls = [
        test_client.post("/internal/telegram/link", headers={"X-Bot-Key": "test-bot-key"}, json=payload).json()["login_url"]
        for _ in range(2)
    ]
    assert urls[0] != urls[1]
    for url in urls:
        token = url.split("token=", 1)[1]
        response = test_client.post("/api/auth/exchange", json={"token": token})
        assert response.status_code == 200
        assert test_client.get("/api/me").json()["telegram_id"] == 990003
        test_client.post("/api/auth/logout")


def _login(test_client: TestClient, telegram_id: int = 990004) -> None:
    link = test_client.post(
        "/internal/telegram/link",
        headers={"X-Bot-Key": "test-bot-key"},
        json={"telegram_id": telegram_id, "full_name": "Aqldor Test", "phone": None},
    )
    token = link.json()["login_url"].split("token=", 1)[1]
    assert test_client.post("/api/auth/exchange", json={"token": token}).status_code == 200


def test_catalog_and_public_lesson_do_not_expose_answers(client) -> None:
    test_client, _, _ = client
    catalog = test_client.get("/api/catalog")
    assert catalog.status_code == 200
    assert len(catalog.json()["courses"]) >= 6

    lesson = test_client.get("/api/lessons/algebra")
    assert lesson.status_code == 200
    assert all("c" not in question and "solution" not in question for question in lesson.json()["quiz"])
    assert test_client.get("/api/lessons/not-found").status_code == 404


def test_attempt_requires_login_and_updates_progress(client) -> None:
    test_client, _, _ = client
    assert test_client.post("/api/lessons/algebra/attempt", json={"answers": [1, 2, 1, 2, 1]}).status_code == 401
    _login(test_client)

    attempt = test_client.post("/api/lessons/algebra/attempt", json={"answers": [1, 2, 1, 2, 1]})
    assert attempt.status_code == 200
    assert attempt.json()["correct"] == 5
    assert attempt.json()["passed"] is True
    assert attempt.json()["mastery"] == 100
    assert len(attempt.json()["solutions"]) == 5

    progress = test_client.get("/api/progress")
    assert progress.status_code == 200
    assert progress.json()["summary"]["completed"] == 1
    assert progress.json()["items"][0]["lesson_slug"] == "algebra"


def test_order_creation_and_validation(client) -> None:
    test_client, _, _ = client
    _login(test_client, telegram_id=990005)
    order = test_client.post(
        "/api/orders",
        json={"item_type": "book", "item_slug": "sat-math-book", "phone": None, "note": "Test"},
    )
    assert order.status_code == 201
    assert order.json()["amount"] == 80000
    assert order.json()["status"] == "pending"
    assert test_client.post("/api/orders", json={"item_type": "course", "item_slug": "sat-math"}).status_code == 422
    assert len(test_client.get("/api/orders").json()["items"]) == 1


def test_admin_panel_requires_role_and_confirms_orders(client) -> None:
    test_client, factory, _ = client
    _login(test_client, telegram_id=990006)
    assert test_client.get("/api/admin/overview").status_code == 403

    async def make_admin() -> None:
        async with factory() as session:
            user = await session.scalar(select(AcademyUser).where(AcademyUser.telegram_id == 990006))
            user.role = "admin"
            await session.commit()
    test_client.portal.call(make_admin)

    overview = test_client.get("/api/admin/overview")
    assert overview.status_code == 200
    assert overview.json()["total_users"] == 1
    assert test_client.get("/api/admin/users").status_code == 200

    order = test_client.post("/api/orders", json={"item_type": "book", "item_slug": "sat-math-book"})
    order_id = order.json()["id"]
    confirmed = test_client.post(f"/api/admin/orders/{order_id}/status", json={"status": "confirmed"})
    assert confirmed.status_code == 200
    assert confirmed.json()["status"] == "confirmed"
    assert test_client.get("/api/admin/export/users.csv").status_code == 200


def test_platform_public_payload_and_design_permissions(client) -> None:
    test_client, factory, _ = client
    public = test_client.get("/api/platform")
    assert public.status_code == 200
    assert public.json()["tests"] == []
    assert "answer" not in str(public.json()["tests"])

    _login(test_client, telegram_id=990007)
    assert test_client.get("/api/admin/platform").status_code == 403
    assert test_client.put("/api/admin/design", json={"navy": "#112233"}).status_code == 403

    async def make_admin() -> None:
        async with factory() as session:
            user = await session.scalar(select(AcademyUser).where(AcademyUser.telegram_id == 990007))
            user.role = "admin"
            await session.commit()
    test_client.portal.call(make_admin)

    design = test_client.put("/api/admin/design", json={"navy": "#112233", "mint": "#55dd99", "radius": 12})
    assert design.status_code == 200
    assert design.json()["design"]["navy"] == "#112233"
    assert test_client.put("/api/admin/design", json={"navy": "javascript:alert(1)"}).status_code == 422
    assert test_client.post("/api/admin/media", json={"data_url": "data:image/png;base64,not-valid"}).status_code == 422
    assert test_client.get("/api/admin/actions").json()["items"][0]["action"] == "design.update"


def test_teacher_test_approval_and_server_scoring(client) -> None:
    test_client, factory, _ = client
    _login(test_client, telegram_id=990008)

    async def make_teacher() -> None:
        async with factory() as session:
            user = await session.scalar(select(AcademyUser).where(AcademyUser.telegram_id == 990008))
            user.role = "teacher"
            await session.commit()
    test_client.portal.call(make_teacher)

    raw = "1. 2 + 2 nechaga teng?\nA) 3\n+B) 4\nC) 5\nD) 6"
    preview = test_client.post("/api/admin/tests/preview", json={"name": "Arifmetika", "section": "SAT Math", "modules": [{"name": "1-modul", "minutes": 5, "raw": raw}]})
    assert preview.status_code == 200
    assert preview.json()["valid"] is True
    assert preview.json()["test"]["status"] == "pending"
    created = test_client.post("/api/admin/tests", json={**preview.json()["test"], "status": "approved"})
    assert created.status_code == 201
    test_id = created.json()["id"]
    assert created.json()["status"] == "pending"
    assert test_client.post(f"/api/tests/{test_id}/submit", json={"answers": [[1]]}).status_code == 404
    assert all("answer" not in question for item in test_client.get("/api/platform").json()["tests"] for module in item["modules"] for question in module["questions"])

    async def make_admin() -> None:
        async with factory() as session:
            user = await session.scalar(select(AcademyUser).where(AcademyUser.telegram_id == 990008))
            user.role = "admin"
            await session.commit()
    test_client.portal.call(make_admin)
    assert test_client.patch(f"/api/admin/tests/{test_id}", json={"status": "approved"}).status_code == 200
    public_test = test_client.get("/api/platform").json()["tests"][0]
    assert public_test["total_questions"] == 1
    assert all("answer" not in question for module in public_test["modules"] for question in module["questions"])

    submitted = test_client.post(f"/api/tests/{test_id}/submit", json={"answers": [[1]]})
    assert submitted.status_code == 200
    assert submitted.json()["correct"] == 1
    assert submitted.json()["percentage"] == 100
    assert submitted.json()["score"] == 800
    assert submitted.json()["correct_answers"] == [[1]]
    assert test_client.post(f"/api/tests/{test_id}/submit", json={"answers": [[9]]}).status_code == 422
