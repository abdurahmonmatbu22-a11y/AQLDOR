"""Sandbox'da Aqldor API va PostgreSQL'ni ishga tushiradi."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import psycopg
import uvicorn
from dotenv import load_dotenv
from embedded_postgres import PostgresServer

ROOT = Path(__file__).resolve().parents[1]
PGDATA = Path("/tmp/ilmzor-live-pg")
sys.path.insert(0, str(ROOT))


def prepare_database() -> str:
    try:
        with psycopg.connect("postgresql://postgres:@/postgres?host=/tmp/ilmzor-live-pg", connect_timeout=2):
            pass
    except psycopg.OperationalError:
        PostgresServer(PGDATA, cleanup_mode=None)

    with psycopg.connect("postgresql://postgres:@/postgres?host=/tmp/ilmzor-live-pg", autocommit=True) as connection:
        exists = connection.execute("SELECT 1 FROM pg_database WHERE datname='ziyoacademy'").fetchone()
        if not exists:
            connection.execute("CREATE DATABASE ziyoacademy")
    url = "postgresql://postgres:@/ziyoacademy?host=/tmp/ilmzor-live-pg"
    from scripts.migrate_academy import migrate

    migrate(url)
    return url.replace("postgresql://", "postgresql+asyncpg://")


def main() -> None:
    load_dotenv(ROOT / ".env")
    configured_url = os.getenv("ACADEMY_DATABASE_URL")
    if configured_url:
        # Supabase yoki boshqa tashqi PostgreSQL: lokal bazani ishga tushirmaymiz.
        from scripts.migrate_academy import migrate, verify_rls

        migrate(configured_url)
        verify_rls(configured_url)
        os.environ["ACADEMY_DATABASE_URL"] = configured_url
    else:
        os.environ["ACADEMY_DATABASE_URL"] = prepare_database()
    uvicorn.run("academy.api.main:app", host="0.0.0.0", port=8012, log_level="info")


if __name__ == "__main__":
    main()
