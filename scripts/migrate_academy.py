"""Aqldor migratsiyalarini versiya bo'yicha bir marta qo'llaydi."""

from __future__ import annotations

import os
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parents[1]


def _psycopg_url(database_url: str) -> str:
    url = database_url.replace("postgresql+asyncpg://", "postgresql://")
    url = url.replace("postgresql+psycopg://", "postgresql://")
    return url.replace("ssl=require", "sslmode=require")


def migrate(database_url: str) -> None:
    url = _psycopg_url(database_url)
    with psycopg.connect(url, autocommit=True) as connection:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS academy_schema_migrations ("
            "version TEXT PRIMARY KEY, applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW())"
        )
        applied = {row[0] for row in connection.execute("SELECT version FROM academy_schema_migrations")}
        for migration in sorted((ROOT / "academy" / "migrations").glob("*.sql")):
            if migration.stem in applied:
                continue
            print(f"Aqldor migratsiyasi: {migration.stem}", flush=True)
            connection.execute(migration.read_text())
            connection.execute(
                "INSERT INTO academy_schema_migrations(version) VALUES (%s) ON CONFLICT DO NOTHING",
                (migration.stem,),
            )
    print("Aqldor bazasi tayyor.", flush=True)


def verify_rls(database_url: str) -> None:
    """Backend ulanishidan oldin RLS va asosiy jadvallarni tekshiradi."""
    url = _psycopg_url(database_url)
    with psycopg.connect(url) as connection:
        tables = {
            "academy_users",
            "academy_web_login_tokens",
            "academy_web_sessions",
            "academy_lesson_attempts",
            "academy_lesson_progress",
            "academy_orders",
            "academy_site_state",
            "academy_media",
            "academy_admin_actions",
        }
        rows = connection.execute(
            "SELECT relname, relrowsecurity FROM pg_class "
            "WHERE relname = ANY(%s) AND relnamespace = 'public'::regnamespace",
            (list(tables),),
        ).fetchall()
        if len(rows) != len(tables) or not all(row[1] for row in rows):
            raise RuntimeError("Aqldor RLS tekshiruvi o‘tmadi.")
        role_check = connection.execute(
            "SELECT pg_get_constraintdef(oid) FROM pg_constraint "
            "WHERE conrelid = 'academy_users'::regclass "
            "AND contype = 'c' AND conname = 'academy_users_role_check'"
        ).fetchone()
        if not role_check or "'teacher'" not in role_check[0]:
            raise RuntimeError("Aqldor teacher roli tekshiruvi o‘tmadi.")


if __name__ == "__main__":
    url = os.getenv("ACADEMY_DATABASE_URL")
    if not url:
        raise SystemExit("ACADEMY_DATABASE_URL berilmagan.")
    migrate(url)
    verify_rls(url)
