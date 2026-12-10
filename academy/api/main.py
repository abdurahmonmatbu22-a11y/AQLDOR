"""Aqldor FastAPI ilovasi va xavfsiz kirish endpointlari."""

from __future__ import annotations

import secrets
from datetime import datetime, timezone
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from academy.api import admin, auth, learning, platform_api
from academy.api.config import get_settings
from academy.api.db import get_session

app = FastAPI(
    title="Aqldor API",
    version="0.2.0",
    docs_url="/docs" if get_settings().app_env != "production" else None,
    redoc_url=None,
)
app.include_router(learning.router)
app.include_router(admin.router)
app.include_router(platform_api.public_router)
app.include_router(platform_api.admin_router)


class TelegramLinkRequest(BaseModel):
    telegram_id: int = Field(gt=0)
    full_name: str = Field(min_length=2, max_length=150)
    phone: str | None = Field(default=None, max_length=32)


class ExchangeRequest(BaseModel):
    token: str = Field(min_length=20, max_length=256)


class UserResponse(BaseModel):
    id: int
    telegram_id: int
    full_name: str
    phone: str | None
    role: str


def _require_bot_key(x_bot_key: Annotated[str | None, Header()] = None) -> None:
    expected = get_settings().academy_bot_api_key
    if not expected or not x_bot_key or not secrets.compare_digest(x_bot_key, expected):
        raise HTTPException(status_code=401, detail="Bot kaliti noto‘g‘ri.")


def _set_session_cookie(response: Response, raw_session: str) -> None:
    settings = get_settings()
    response.set_cookie(
        auth.SESSION_COOKIE,
        raw_session,
        max_age=settings.academy_session_ttl_days * 86400,
        httponly=True,
        secure=settings.academy_cookie_secure,
        samesite="lax",
        path="/",
    )


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok", "service": "ziyoacademy", "time": datetime.now(timezone.utc).isoformat()}


@app.post("/internal/telegram/link")
async def telegram_link(
    payload: TelegramLinkRequest,
    response: Response,
    x_bot_key: Annotated[None, Depends(_require_bot_key)] = None,
) -> dict[str, str]:
    try:
        url = await auth.telegram_link(get_settings(), **payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    response.headers["Cache-Control"] = "no-store"
    return {"login_url": url}


@app.post("/api/auth/exchange")
async def exchange(
    payload: ExchangeRequest,
    response: Response,
    request: Request,
) -> dict[str, str]:
    try:
        raw_session = await auth.exchange_login_token(get_settings(), payload.token)
    except auth.AuthenticationError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    _set_session_cookie(response, raw_session)
    response.headers["Cache-Control"] = "no-store"
    return {"status": "ok"}


@app.post("/api/auth/logout")
async def logout(request: Request, response: Response) -> dict[str, str]:
    await auth.revoke_session(request.cookies.get(auth.SESSION_COOKIE))
    response.delete_cookie(auth.SESSION_COOKIE, path="/", httponly=True, samesite="lax")
    return {"status": "ok"}


@app.get("/api/me", response_model=UserResponse)
async def me(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> UserResponse:
    user = await auth.get_user_for_session(session, request.cookies.get(auth.SESSION_COOKIE))
    if user is None:
        raise HTTPException(status_code=401, detail="Kabinetga kirish kerak.")
    return UserResponse(
        id=user.id,
        telegram_id=user.telegram_id,
        full_name=user.full_name,
        phone=user.phone,
        role=user.role,
    )
