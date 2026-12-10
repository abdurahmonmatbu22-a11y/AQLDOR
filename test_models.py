"""SQLAlchemy modellari va SQL migratsiyasi uzaro mosligini tekshiradi."""

from __future__ import annotations

import re
from pathlib import Path

from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateIndex, CreateTable

from backend.db.models import Base


ROOT = Path(__file__).resolve().parents[1]
MIGRATIONS_DIR = ROOT / "db" / "migrations"


def test_sql_and_models_have_same_tables() -> None:
    sql_text = "\n".join(path.read_text() for path in sorted(MIGRATIONS_DIR.glob("*.sql")))
    sql_tables = set(re.findall(r"CREATE TABLE(?:\s+IF NOT EXISTS)?\s+(\w+)\s*\(", sql_text))
    model_tables = set(Base.metadata.tables)

    assert sql_tables == model_tables, (
        f"SQL va modellar farq qiladi. "
        f"Faqat SQL: {sorted(sql_tables - model_tables)}; "
        f"Faqat modellar: {sorted(model_tables - sql_tables)}"
    )


def test_all_models_compile_for_postgresql() -> None:
    dialect = postgresql.dialect()

    for table in Base.metadata.sorted_tables:
        str(CreateTable(table).compile(dialect=dialect))


def test_submission_is_unique_per_user_and_test() -> None:
    table = Base.metadata.tables["submissions"]
    unique_columns = {
        tuple(column.name for column in constraint.columns)
        for constraint in table.constraints
        if constraint.__class__.__name__ == "UniqueConstraint"
    }

    assert ("user_id", "test_id") in unique_columns


def test_required_indexes_exist() -> None:
    indexes = {
        index.name
        for table in Base.metadata.tables.values()
        for index in table.indexes
    }

    assert "idx_submissions_user" in indexes
    assert "idx_submissions_test" in indexes
    assert "idx_submissions_test_rank" in indexes
    assert "idx_events_created" in indexes
    assert "idx_scheduled_due" in indexes


def test_rank_index_compiles_with_postgresql_ordering() -> None:
    table = Base.metadata.tables["submissions"]
    index = next(index for index in table.indexes if index.name == "idx_submissions_test_rank")
    sql = str(CreateIndex(index).compile(dialect=postgresql.dialect()))

    assert "score desc" in sql.lower()
    assert "submitted_at asc" in sql.lower()
