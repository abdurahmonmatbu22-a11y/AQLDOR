"""Barcha SQL migratsiyalarini versiya bo'yicha bir marta qo'llaydi."""

from __future__ import annotations

import os
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parents[1]


def migrate(database_url: str) -> None:
    async_url = database_url.replace("postgresql+asyncpg://", "postgresql://")
    async_url = async_url.replace("postgresql+psycopg://", "postgresql://")
    # Supabase ba'zan SQLAlchemy uslubidagi `ssl=require` parametrini beradi.
    async_url = async_url.replace("ssl=require", "sslmode=require")
    with psycopg.connect(async_url, autocommit=True) as connection:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS schema_migrations ("
            "version TEXT PRIMARY KEY, applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW())"
        )
        applied = {
            row[0]
            for row in connection.execute("SELECT version FROM schema_migrations")
        }
        for migration in sorted((ROOT / "db" / "migrations").glob("*.sql")):
            if migration.stem in applied:
                continue
            print(f"Migratsiya qo'llanmoqda: {migration.stem}", flush=True)
            connection.execute(migration.read_text())
            connection.execute(
                "INSERT INTO schema_migrations (version) VALUES (%s) "
                "ON CONFLICT (version) DO NOTHING",
                (migration.stem,),
            )
    print("Migratsiyalar tayyor.", flush=True)


if __name__ == "__main__":
    url = os.getenv("TEST_DATABASE_URL") or os.getenv("DATABASE_URL")
    if not url:
        raise SystemExit("TEST_DATABASE_URL yoki DATABASE_URL berilmagan.")
    migrate(url)
