"""Bot polling heartbeat va PostgreSQL ulanishini tekshiradi."""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import psycopg


def main() -> int:
    heartbeat = Path(os.getenv("BOT_HEARTBEAT_FILE", "/tmp/ilmzor-bot-heartbeat"))
    try:
        age = time.time() - heartbeat.stat().st_mtime
        if age > int(os.getenv("BOT_HEARTBEAT_MAX_AGE", "90")):
            print(f"Bot heartbeat eskirgan: {age:.0f}s", file=sys.stderr)
            return 1
    except OSError as exc:
        print(f"Heartbeat topilmadi: {exc}", file=sys.stderr)
        return 1

    url = os.getenv("DATABASE_URL", "").replace("postgresql+asyncpg://", "postgresql://")
    url = url.replace("postgresql+psycopg://", "postgresql://")
    try:
        with psycopg.connect(url, connect_timeout=5) as connection:
            connection.execute("SELECT 1")
    except (psycopg.Error, OSError) as exc:
        print(f"DB ulanmadi: {type(exc).__name__}", file=sys.stderr)
        return 1
    print("Bot va DB sog‘lom.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
