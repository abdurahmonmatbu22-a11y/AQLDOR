"""Aqldor backend sozlamalari.

Maxfiy qiymatlar faqat muhit o'zgaruvchilaridan (.env orqali) o'qiladi.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    database_url: str = Field(
        default="postgresql+asyncpg://ilmzor:ilmzor@localhost:5432/ilmzor",
        description="SQLAlchemy uchun async PostgreSQL URL",
    )
    database_pool_size: int = Field(default=20, ge=1, le=100)
    database_max_overflow: int = Field(default=10, ge=0, le=100)
    database_pool_timeout: int = Field(default=30, ge=1)
    database_pool_recycle: int = Field(default=1800, ge=60)

    # Telegram bot
    telegram_bot_token: str = Field(default="", description="BotFather tokeni")
    telegram_admin_ids: str = Field(
        default="", description="Admin Telegram ID'lari, vergul bilan"
    )
    registration_timeout_minutes: int = Field(default=10, ge=1, le=60)
    polling_timeout_seconds: int = Field(default=30, ge=10, le=60)

    # Aqldor
    academy_api_url: str = Field(default="http://127.0.0.1:8012")
    academy_bot_api_key: str = Field(default="")
    academy_web_public_url: str = Field(default="http://localhost:3000")

    # Ilova va log
    app_env: str = Field(default="development")
    log_level: str = Field(default="INFO")
    log_file: str = Field(default="logs/bot.log")
    log_max_bytes: int = Field(default=10 * 1024 * 1024)
    log_backup_count: int = Field(default=5)
    timezone: str = Field(default="Asia/Tashkent")

    @property
    def admin_ids(self) -> tuple[int, ...]:
        """`.env` dagi admin ID'larini tuple ko'rinishida qaytaradi."""
        if not self.telegram_admin_ids.strip():
            return ()
        result: list[int] = []
        for item in self.telegram_admin_ids.split(","):
            item = item.strip()
            if not item:
                continue
            try:
                result.append(int(item))
            except ValueError:
                continue
        return tuple(dict.fromkeys(result))


@lru_cache
def get_settings() -> Settings:
    return Settings()
