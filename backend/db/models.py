"""Aqldor loyihasi uchun SQLAlchemy 2.0 modellari.

SQL migratsiyasi: db/migrations/001_initial.sql
Bu fayldagi jadval nomlari va maydonlar migratsiya bilan bir xil bo'lishi kerak.
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CHAR,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Identity,
    Index,
    Integer,
    MetaData,
    Numeric,
    Text,
    UniqueConstraint,
    text as sa_text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Barcha modellar uchun umumiy deklarativ asos."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class TimestampMixin:
    """created_at va updated_at maydonlarini qo'shadi."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sa_text("NOW()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sa_text("NOW()")
    )


class Course(Base, TimestampMixin):
    __tablename__ = "courses"

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    slug: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    title_uz: Mapped[str] = mapped_column(Text, nullable=False)
    starts_on: Mapped[date | None] = mapped_column(Date)
    ends_on: Mapped[date | None] = mapped_column(Date)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    __table_args__ = (
        CheckConstraint(
            "starts_on IS NULL OR ends_on IS NULL OR ends_on >= starts_on",
            name="ck_courses_dates",
        ),
    )


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    telegram_id: Mapped[int | None] = mapped_column(BigInteger, unique=True)
    full_name: Mapped[str] = mapped_column(Text, nullable=False)
    phone: Mapped[str | None] = mapped_column(Text)
    phone_normalized: Mapped[str | None] = mapped_column(Text)
    phone_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    telegram_username: Mapped[str | None] = mapped_column(Text)
    grade: Mapped[int | None] = mapped_column(Integer)
    role: Mapped[str] = mapped_column(Text, nullable=False, default="student")
    is_blocked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    blocked_reason: Mapped[str | None] = mapped_column(Text)
    registered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sa_text("NOW()")
    )
    last_active_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        CheckConstraint(
            "role IN ('student', 'admin', 'superadmin')", name="ck_users_role"
        ),
        CheckConstraint(
            "grade IS NULL OR grade BETWEEN 7 AND 11", name="ck_users_grade"
        ),
        CheckConstraint(
            "char_length(trim(full_name)) BETWEEN 2 AND 150",
            name="ck_users_full_name",
        ),
        Index("idx_users_phone", "phone"),
        Index("idx_users_phone_normalized", "phone_normalized"),
        Index(
            "uq_users_verified_phone",
            "phone_normalized",
            unique=True,
            postgresql_where=sa_text("phone_verified_at IS NOT NULL"),
        ),
        Index("idx_users_role", "role"),
        Index("idx_users_grade", "grade"),
        Index("idx_users_registered_at", "registered_at"),
    )


class UserSetting(Base):
    __tablename__ = "user_settings"

    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    notifications_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    timezone: Mapped[str] = mapped_column(Text, nullable=False, default="Asia/Tashkent")
    language: Mapped[str] = mapped_column(Text, nullable=False, default="uz")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sa_text("NOW()")
    )

    __table_args__ = (
        CheckConstraint("language IN ('uz', 'en')", name="ck_user_settings_language"),
    )


class UserFsmState(Base):
    __tablename__ = "user_fsm_states"

    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    state: Mapped[str] = mapped_column(Text, nullable=False)
    data: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=sa_text("'{}'::jsonb")
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sa_text("NOW()")
    )


class AuthOtp(Base):
    __tablename__ = "auth_otps"

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    phone: Mapped[str] = mapped_column(Text, nullable=False)
    code_hash: Mapped[str] = mapped_column(Text, nullable=False)
    purpose: Mapped[str] = mapped_column(Text, nullable=False, default="login")
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sa_text("NOW()")
    )

    __table_args__ = (
        CheckConstraint(
            "purpose IN ('login', 'register', 'link_telegram')",
            name="ck_auth_otps_purpose",
        ),
        CheckConstraint("attempts >= 0", name="ck_auth_otps_attempts"),
        Index("idx_auth_otps_phone", "phone", "created_at"),
        Index(
            "idx_auth_otps_expires",
            "expires_at",
            postgresql_where=sa_text("consumed_at IS NULL"),
        ),
    )


class AuthToken(Base):
    __tablename__ = "auth_tokens"

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    token_hash: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    channel: Mapped[str] = mapped_column(Text, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sa_text("NOW()")
    )

    __table_args__ = (
        CheckConstraint(
            "channel IN ('sms', 'telegram', 'web')", name="ck_auth_tokens_channel"
        ),
        Index("idx_auth_tokens_user", "user_id"),
        Index(
            "idx_auth_tokens_expires",
            "expires_at",
            postgresql_where=sa_text("revoked_at IS NULL"),
        ),
    )


class ProcessedUpdate(Base):
    __tablename__ = "processed_updates"

    update_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    processed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sa_text("NOW()")
    )


class UserRateLimit(Base):
    __tablename__ = "user_rate_limits"

    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    window_started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sa_text("NOW()")
    )
    message_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    blocked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sa_text("NOW()")
    )

    __table_args__ = (
        CheckConstraint("message_count >= 0", name="ck_user_rate_limits_count"),
    )


class Topic(Base, TimestampMixin):
    __tablename__ = "topics"

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, unique=True)
    name_en: Mapped[str] = mapped_column(Text, nullable=False)
    name_uz: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    __table_args__ = (Index("idx_topics_sort", "sort_order"),)


class Test(Base, TimestampMixin):
    __tablename__ = "tests"

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    course_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False
    )
    day: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    total_q: Mapped[int] = mapped_column(Integer, nullable=False)
    answer_key: Mapped[str] = mapped_column(Text, nullable=False)
    is_open: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    opens_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    closes_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    duration_min: Mapped[int] = mapped_column(Integer, nullable=False, default=45)
    created_by: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="SET NULL")
    )

    __table_args__ = (
        CheckConstraint("day > 0", name="ck_tests_day"),
        CheckConstraint("total_q > 0", name="ck_tests_total_q"),
        CheckConstraint("answer_key ~ '^[ABCD]+$'", name="ck_tests_answer_key"),
        CheckConstraint(
            "char_length(answer_key) = total_q", name="ck_tests_answer_key_length"
        ),
        CheckConstraint("duration_min > 0", name="ck_tests_duration"),
        CheckConstraint(
            "opens_at IS NULL OR closes_at IS NULL OR closes_at > opens_at",
            name="ck_tests_open_window",
        ),
        UniqueConstraint("course_id", "day", name="uq_tests_course_day"),
        Index("idx_tests_course_day", "course_id", "day"),
        Index("idx_tests_open", "is_open", "opens_at", "closes_at"),
    )


class TestQuestion(Base):
    __tablename__ = "test_questions"

    test_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("tests.id", ondelete="CASCADE"), primary_key=True
    )
    q_no: Mapped[int] = mapped_column(Integer, primary_key=True)
    topic_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("topics.id", ondelete="SET NULL")
    )

    __table_args__ = (
        CheckConstraint("q_no > 0", name="ck_test_questions_q_no"),
        Index("idx_test_questions_topic", "topic_id"),
    )


class Question(Base, TimestampMixin):
    __tablename__ = "questions"

    test_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    q_no: Mapped[int] = mapped_column(Integer, primary_key=True)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    options: Mapped[dict[str, str]] = mapped_column(JSONB, nullable=False)
    correct_answer: Mapped[str] = mapped_column(CHAR(1), nullable=False)
    explanation: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        ForeignKeyConstraint(
            ["test_id", "q_no"],
            ["test_questions.test_id", "test_questions.q_no"],
            ondelete="CASCADE",
            name="fk_questions_test_id_q_no_test_questions",
        ),
        CheckConstraint(
            "correct_answer IN ('A', 'B', 'C', 'D')", name="ck_questions_correct_answer"
        ),
        CheckConstraint(
            "jsonb_typeof(options) = 'object'", name="ck_questions_options_object"
        ),
        CheckConstraint(
            "options ?& ARRAY['A', 'B', 'C', 'D']", name="ck_questions_options_keys"
        ),
        CheckConstraint(
            "jsonb_typeof(options -> 'A') = 'string' AND "
            "jsonb_typeof(options -> 'B') = 'string' AND "
            "jsonb_typeof(options -> 'C') = 'string' AND "
            "jsonb_typeof(options -> 'D') = 'string'",
            name="ck_questions_options_text",
        ),
        Index("idx_questions_test", "test_id", "q_no"),
    )


class Submission(Base):
    __tablename__ = "submissions"

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    test_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("tests.id", ondelete="CASCADE"), nullable=False
    )
    answers: Mapped[str] = mapped_column(Text, nullable=False)
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    total_q: Mapped[int] = mapped_column(Integer, nullable=False)
    percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    time_spent_s: Mapped[int | None] = mapped_column(Integer)
    topic_results: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=sa_text("'{}'::jsonb")
    )
    source: Mapped[str] = mapped_column(Text, nullable=False, default="web")
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sa_text("NOW()")
    )

    __table_args__ = (
        CheckConstraint("answers ~ '^[ABCD]+$'", name="ck_submissions_answers"),
        CheckConstraint("score >= 0", name="ck_submissions_score"),
        CheckConstraint("total_q > 0", name="ck_submissions_total_q"),
        CheckConstraint(
            "percent BETWEEN 0 AND 100", name="ck_submissions_percent"
        ),
        CheckConstraint(
            "time_spent_s IS NULL OR time_spent_s >= 0", name="ck_submissions_time"
        ),
        CheckConstraint(
            "source IN ('telegram', 'web', 'admin')", name="ck_submissions_source"
        ),
        UniqueConstraint("user_id", "test_id", name="uq_submissions_user_test"),
        Index("idx_submissions_user", "user_id"),
        Index("idx_submissions_test", "test_id"),
        Index(
            "idx_submissions_test_rank",
            "test_id",
            "score",
            "submitted_at",
            postgresql_ops={"score": "desc", "submitted_at": "asc"},
        ),
        Index("idx_submissions_submitted_at", "submitted_at"),
    )


class Attendance(Base):
    __tablename__ = "attendance"

    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    course_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("courses.id", ondelete="CASCADE"), primary_key=True
    )
    day: Mapped[int] = mapped_column(Integer, primary_key=True)
    marked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sa_text("NOW()")
    )

    __table_args__ = (
        CheckConstraint("day > 0", name="ck_attendance_day"),
        Index("idx_attendance_course_day", "course_id", "day"),
    )


class ScheduledPost(Base, TimestampMixin):
    __tablename__ = "scheduled_posts"

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    course_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("courses.id", ondelete="CASCADE")
    )
    chat_id: Mapped[int | None] = mapped_column(BigInteger)
    audience: Mapped[str] = mapped_column(Text, nullable=False, default="all")
    text: Mapped[str] = mapped_column(Text, nullable=False)
    run_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="queued")
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    next_retry_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error: Mapped[str | None] = mapped_column(Text)
    created_by: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="SET NULL")
    )

    __table_args__ = (
        CheckConstraint(
            "audience IN ('all', 'registered', 'not_submitted', 'admins')",
            name="ck_scheduled_posts_audience",
        ),
        CheckConstraint(
            "status IN ('queued', 'sending', 'sent', 'failed', 'cancelled')",
            name="ck_scheduled_posts_status",
        ),
        CheckConstraint("attempts >= 0", name="ck_scheduled_posts_attempts"),
        Index(
            "idx_scheduled_due",
            "run_at",
            postgresql_where=sa_text("status = 'queued'"),
        ),
        Index(
            "idx_scheduled_retry",
            "next_retry_at",
            postgresql_where=sa_text(
                "status = 'queued' AND next_retry_at IS NOT NULL"
            ),
        ),
    )


class NotificationDelivery(Base):
    __tablename__ = "notification_deliveries"

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    scheduled_post_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("scheduled_posts.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE")
    )
    chat_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    run_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sa_text("NOW()")
    )
    status: Mapped[str] = mapped_column(Text, nullable=False, default="queued")
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    next_retry_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sa_text("NOW()")
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('queued', 'sending', 'sent', 'failed', 'skipped')",
            name="ck_notification_deliveries_status",
        ),
        CheckConstraint(
            "attempts >= 0", name="ck_notification_deliveries_attempts"
        ),
        UniqueConstraint(
            "scheduled_post_id", "chat_id", name="uq_notification_deliveries_post_chat"
        ),
        Index(
            "idx_notification_due",
            "run_at",
            postgresql_where=sa_text("status = 'queued'"),
        ),
        Index(
            "idx_notification_retry",
            "next_retry_at",
            postgresql_where=sa_text(
                "status = 'queued' AND next_retry_at IS NOT NULL"
            ),
        ),
    )


class QuestionThread(Base, TimestampMixin):
    __tablename__ = "question_threads"

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    course_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("courses.id", ondelete="SET NULL")
    )
    text: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="open")
    assigned_admin_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="SET NULL")
    )
    last_admin_reminder_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    answered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    source_chat_id: Mapped[int | None] = mapped_column(BigInteger)
    source_message_id: Mapped[int | None] = mapped_column(BigInteger)
    admin_chat_id: Mapped[int | None] = mapped_column(BigInteger)
    admin_message_id: Mapped[int | None] = mapped_column(BigInteger)

    __table_args__ = (
        CheckConstraint(
            "status IN ('open', 'answered', 'closed')", name="ck_question_threads_status"
        ),
        Index("idx_question_threads_user", "user_id", "created_at"),
        Index("idx_question_threads_status", "status", "created_at"),
        Index(
            "idx_question_threads_source_message",
            "source_chat_id",
            "source_message_id",
        ),
    )


class QuestionMessage(Base):
    __tablename__ = "question_messages"

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    thread_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("question_threads.id", ondelete="CASCADE"), nullable=False
    )
    author_user_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="SET NULL")
    )
    direction: Mapped[str] = mapped_column(Text, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sa_text("NOW()")
    )

    __table_args__ = (
        CheckConstraint(
            "direction IN ('user_to_admin', 'admin_to_user', 'system')",
            name="ck_question_messages_direction",
        ),
        Index("idx_question_messages_thread", "thread_id", "created_at"),
    )


class Event(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    user_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="SET NULL")
    )
    event_type: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=sa_text("'{}'::jsonb")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sa_text("NOW()")
    )

    __table_args__ = (
        Index("idx_events_created", "created_at"),
        Index("idx_events_user", "user_id", "created_at"),
        Index("idx_events_type", "event_type", "created_at"),
    )


class SystemSetting(Base):
    __tablename__ = "system_settings"

    key: Mapped[str] = mapped_column(Text, primary_key=True)
    value: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sa_text("NOW()")
    )


class SchemaMigration(Base):
    __tablename__ = "schema_migrations"

    version: Mapped[str] = mapped_column(Text, primary_key=True)
    applied_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sa_text("NOW()")
    )


class UserCourse(Base):
    __tablename__ = "user_courses"

    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    course_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("courses.id", ondelete="CASCADE"), primary_key=True
    )
    status: Mapped[str] = mapped_column(Text, nullable=False, default="active")
    enrolled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sa_text("NOW()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sa_text("NOW()")
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'completed', 'left')",
            name="ck_user_courses_status",
        ),
        Index("idx_user_courses_course", "course_id", "status"),
    )


class TestAttempt(Base):
    __tablename__ = "test_attempts"

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    test_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("tests.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(Text, nullable=False, default="in_progress")
    answers_draft: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=sa_text("'{}'::jsonb")
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sa_text("NOW()")
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sa_text("NOW()")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sa_text("NOW()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sa_text("NOW()")
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('in_progress', 'submitted', 'expired')",
            name="ck_test_attempts_status",
        ),
        CheckConstraint(
            "jsonb_typeof(answers_draft) = 'object'",
            name="ck_test_attempts_draft",
        ),
        CheckConstraint("expires_at > started_at", name="ck_test_attempts_expiry"),
        CheckConstraint(
            "status <> 'submitted' OR submitted_at IS NOT NULL",
            name="ck_test_attempts_submitted_at",
        ),
        UniqueConstraint("user_id", "test_id", name="uq_test_attempts_user_test"),
        Index("idx_test_attempts_user", "user_id", "started_at"),
        Index(
            "idx_test_attempts_due",
            "expires_at",
            postgresql_where=sa_text("status = 'in_progress'"),
        ),
    )
