"""Aqldor sozlamalari. Maxfiy qiymatlar faqat muhit o'zgaruvchilarida."""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AcademySettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    academy_database_url: str = Field(
        default="postgresql+asyncpg://postgres:@/ziyoacademy?host=/tmp/ilmzor-live-pg"
    )
    academy_bot_api_key: str = Field(default="")
    academy_web_public_url: str = Field(default="http://localhost:3000")
    academy_login_ttl_seconds: int = Field(default=600, ge=60, le=1800)
    academy_session_ttl_days: int = Field(default=7, ge=1, le=30)
    academy_cookie_secure: bool = Field(default=False)
    app_env: str = Field(default="development")


@lru_cache
def get_settings() -> AcademySettings:
    return AcademySettings()
