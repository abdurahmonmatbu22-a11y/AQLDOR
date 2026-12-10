"""Sandbox ichida PostgreSQL va Telegram botni birga ishga tushiradi.

Bu skript lokal ishlab chiqish uchun. Production uchun docker-compose ishlatiladi.
"""

from __future__ import annotations

import asyncio
import os
import shutil
import sys
from pathlib import Path

import psycopg
from embedded_postgres import PostgresServer

ROOT = Path(__file__).resolve().parents[1]
PGDATA = Path("/tmp/ilmzor-live-pg")


def prepare_database() -> str:
    """Embedded PostgreSQL'ni tayyorlaydi va async URL qaytaradi."""
    if PGDATA.exists() and not (PGDATA / "PG_VERSION").exists():
        shutil.rmtree(PGDATA, ignore_errors=True)

    server = PostgresServer(PGDATA, cleanup_mode=None)
    admin_uri = server.get_uri(database="postgres")

    with psycopg.connect(admin_uri, autocommit=True) as connection:
        exists = connection.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", ("ilmzor",)
        ).fetchone()
        if not exists:
            connection.execute("CREATE DATABASE ilmzor")

    database_uri = server.get_uri(database="ilmzor")
    from scripts.migrate import migrate

    migrate(database_uri)

    print(f"DB_READY={database_uri}", flush=True)
    return database_uri.replace("postgresql://", "postgresql+asyncpg://")


def main() -> None:
    # Skriptlar va bot paketlari loyiha root'idan topilishi kerak.
    sys.path.insert(0, str(ROOT))
    async_database_url = prepare_database()
    os.environ["DATABASE_URL"] = async_database_url

    # Muhit o'zgaruvchisi backend modullari import qilinishidan oldin o'rnatilishi kerak.
    from bot.main import main as bot_main

    asyncio.run(bot_main())


if __name__ == "__main__":
    main()
