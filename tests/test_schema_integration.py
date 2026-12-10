"""Haqiqiy PostgreSQL da migratsiya va constraint'larni tekshiradi.

Ishga tushirish:
    TEST_DATABASE_URL=postgresql://... pytest tests/test_schema_integration.py
"""

from __future__ import annotations

import os
import uuid
from pathlib import Path

import pytest

psycopg = pytest.importorskip("psycopg")

ROOT = Path(__file__).resolve().parents[1]
MIGRATIONS_DIR = ROOT / "db" / "migrations"
VERIFY = ROOT / "db" / "verify.sql"
VERIFY_002 = ROOT / "db" / "verify_002.sql"
VERIFY_003 = ROOT / "db" / "verify_003.sql"


@pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"),
    reason="TEST_DATABASE_URL berilmagan; integratsion test o'tkazib yuborildi",
)
def test_migration_and_constraints_on_postgresql() -> None:
    schema_name = f"ilmzor_test_{uuid.uuid4().hex}"
    database_url = os.environ["TEST_DATABASE_URL"]
    database_url = database_url.replace("postgresql+asyncpg://", "postgresql://")
    database_url = database_url.replace("postgresql+psycopg://", "postgresql://")

    with psycopg.connect(database_url, autocommit=True) as connection:
        connection.execute(f'CREATE SCHEMA "{schema_name}"')
        try:
            connection.execute(f'SET search_path TO "{schema_name}", public')
            for migration in sorted(MIGRATIONS_DIR.glob("*.sql")):
                connection.execute(migration.read_text())
            connection.execute(VERIFY.read_text())
            connection.execute(VERIFY_002.read_text())
            connection.execute(VERIFY_003.read_text())
        finally:
            connection.execute('RESET search_path')
            connection.execute(f'DROP SCHEMA IF EXISTS "{schema_name}" CASCADE')
