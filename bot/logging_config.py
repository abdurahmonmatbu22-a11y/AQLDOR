"""Bot uchun konsol va aylanadigan fayl loglari."""

from __future__ import annotations

import copy
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from backend.config import get_settings


def redact_secrets(message: str) -> str:
    """Berilgan matndan token va DB parolini olib tashlaydi."""
    settings = get_settings()
    secrets = (
        settings.telegram_bot_token,
        settings.database_url.split("://", 1)[-1].split("@", 1)[0],
    )
    for secret in secrets:
        if secret and len(secret) > 4:
            message = message.replace(secret, "[REDACTED]")
    return message


class SecretRedactionFilter(logging.Filter):
    """Token va parolning log/exception ichida ko'rinmasligini ta'minlaydi."""

    def __init__(self) -> None:
        super().__init__()
        self.secrets = [
            get_settings().telegram_bot_token,
            get_settings().database_url.split("://", 1)[-1].split("@", 1)[0],
        ]

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = redact_secrets(record.getMessage())
        record.args = ()
        return True


class SecretRedactionFormatter(logging.Formatter):
    """Formatlangan log va to'liq traceback ichidagi maxfiylikni yashiradi."""

    def format(self, record: logging.LogRecord) -> str:
        safe_record = copy.copy(record)
        if record.exc_info:
            safe_record.exc_text = self.formatException(record.exc_info)
        rendered = super().format(safe_record)
        return redact_secrets(rendered)


def setup_logging() -> None:
    settings = get_settings()
    log_path = Path(settings.log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    formatter = SecretRedactionFormatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = RotatingFileHandler(
        filename=log_path,
        maxBytes=settings.log_max_bytes,
        backupCount=settings.log_backup_count,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(logging.DEBUG)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(settings.log_level.upper())

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    root_logger.handlers.clear()
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)

    # Aiogram/HTTP ichki loglari juda batafsil bo'lmasin.
    logging.getLogger("aiogram.event").setLevel(logging.WARNING)
    logging.getLogger("aiohttp.access").setLevel(logging.WARNING)
