-- Aqldor baza sxemasi: 1-bosqich
-- PostgreSQL 16+ uchun mo'ljallangan.
-- Bu migratsiya bot, sayt va admin panel uchun yagona manba bo'ladi.

BEGIN;

-- ============================================================
-- KURSLAR VA FOYDALANUVCHILAR
-- ============================================================

CREATE TABLE courses (
    id              SERIAL PRIMARY KEY,
    slug            TEXT NOT NULL UNIQUE,
    title           TEXT NOT NULL,
    title_uz        TEXT NOT NULL,
    starts_on       DATE,
    ends_on         DATE,
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_courses_dates CHECK (
        starts_on IS NULL OR ends_on IS NULL OR ends_on >= starts_on
    )
);

CREATE TABLE users (
    id                  BIGSERIAL PRIMARY KEY,
    telegram_id         BIGINT UNIQUE,
    full_name           TEXT NOT NULL,
    phone               TEXT,
    grade               INTEGER,
    role                TEXT NOT NULL DEFAULT 'student',
    is_blocked          BOOLEAN NOT NULL DEFAULT FALSE,
    registered_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_active_at      TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_users_role CHECK (role IN ('student', 'admin', 'superadmin')),
    CONSTRAINT ck_users_grade CHECK (grade IS NULL OR grade BETWEEN 7 AND 11),
    CONSTRAINT ck_users_full_name CHECK (char_length(trim(full_name)) BETWEEN 2 AND 150)
);

CREATE TABLE user_settings (
    user_id                 BIGINT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    notifications_enabled   BOOLEAN NOT NULL DEFAULT TRUE,
    timezone                TEXT NOT NULL DEFAULT 'Asia/Tashkent',
    language                TEXT NOT NULL DEFAULT 'uz',
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_user_settings_language CHECK (language IN ('uz', 'en'))
);

-- Bot ro'yxatdan o'tish holati RAM da emas, bazada saqlanadi.
CREATE TABLE user_fsm_states (
    user_id     BIGINT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    state       TEXT NOT NULL,
    data        JSONB NOT NULL DEFAULT '{}'::jsonb,
    expires_at  TIMESTAMPTZ NOT NULL,
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Saytga telefon/OTP orqali kirish uchun.
CREATE TABLE auth_otps (
    id          BIGSERIAL PRIMARY KEY,
    phone       TEXT NOT NULL,
    code_hash   TEXT NOT NULL,
    purpose     TEXT NOT NULL DEFAULT 'login',
    attempts    INTEGER NOT NULL DEFAULT 0,
    expires_at  TIMESTAMPTZ NOT NULL,
    consumed_at TIMESTAMPTZ,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_auth_otps_purpose CHECK (purpose IN ('login', 'register', 'link_telegram')),
    CONSTRAINT ck_auth_otps_attempts CHECK (attempts >= 0)
);

CREATE TABLE auth_tokens (
    id          BIGSERIAL PRIMARY KEY,
    user_id     BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash  TEXT NOT NULL UNIQUE,
    channel     TEXT NOT NULL,
    expires_at  TIMESTAMPTZ NOT NULL,
    revoked_at  TIMESTAMPTZ,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_auth_tokens_channel CHECK (channel IN ('sms', 'telegram', 'web'))
);

-- Telegram update_id bir marta ishlashini kafolatlaydi.
CREATE TABLE processed_updates (
    update_id       BIGINT PRIMARY KEY,
    processed_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Antispam uchun qisqa oyna hisoblagichi.
CREATE TABLE user_rate_limits (
    user_id             BIGINT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    window_started_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    message_count       INTEGER NOT NULL DEFAULT 0,
    blocked_until       TIMESTAMPTZ,
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_user_rate_limits_count CHECK (message_count >= 0)
);

-- ============================================================
-- MAVZULAR, TESTLAR VA SAVOLLAR
-- ============================================================

CREATE TABLE topics (
    id          SERIAL PRIMARY KEY,
    sort_order  INTEGER NOT NULL UNIQUE,
    name_en     TEXT NOT NULL,
    name_uz     TEXT NOT NULL,
    is_active   BOOLEAN NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE tests (
    id              SERIAL PRIMARY KEY,
    course_id       INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    day             INTEGER NOT NULL,
    title           TEXT NOT NULL,
    total_q         INTEGER NOT NULL,
    answer_key      TEXT NOT NULL,
    is_open         BOOLEAN NOT NULL DEFAULT FALSE,
    opens_at        TIMESTAMPTZ,
    closes_at       TIMESTAMPTZ,
    duration_min    INTEGER NOT NULL DEFAULT 45,
    created_by      BIGINT REFERENCES users(id) ON DELETE SET NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_tests_day CHECK (day > 0),
    CONSTRAINT ck_tests_total_q CHECK (total_q > 0),
    CONSTRAINT ck_tests_answer_key CHECK (answer_key ~ '^[ABCD]+$'),
    CONSTRAINT ck_tests_answer_key_length CHECK (char_length(answer_key) = total_q),
    CONSTRAINT ck_tests_duration CHECK (duration_min > 0),
    CONSTRAINT ck_tests_open_window CHECK (
        opens_at IS NULL OR closes_at IS NULL OR closes_at > opens_at
    ),
    CONSTRAINT uq_tests_course_day UNIQUE (course_id, day)
);

CREATE TABLE test_questions (
    test_id     INTEGER NOT NULL REFERENCES tests(id) ON DELETE CASCADE,
    q_no        INTEGER NOT NULL,
    topic_id    INTEGER REFERENCES topics(id) ON DELETE SET NULL,
    PRIMARY KEY (test_id, q_no),
    CONSTRAINT ck_test_questions_q_no CHECK (q_no > 0)
);

CREATE TABLE questions (
    test_id         INTEGER NOT NULL,
    q_no            INTEGER NOT NULL,
    question_text   TEXT NOT NULL,
    options         JSONB NOT NULL,
    correct_answer  CHAR(1) NOT NULL,
    explanation     TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (test_id, q_no),
    FOREIGN KEY (test_id, q_no) REFERENCES test_questions(test_id, q_no) ON DELETE CASCADE,
    CONSTRAINT ck_questions_correct_answer CHECK (correct_answer IN ('A', 'B', 'C', 'D')),
    CONSTRAINT ck_questions_options_object CHECK (jsonb_typeof(options) = 'object'),
    CONSTRAINT ck_questions_options_keys CHECK (options ?& ARRAY['A', 'B', 'C', 'D']),
    CONSTRAINT ck_questions_options_text CHECK (
        jsonb_typeof(options -> 'A') = 'string' AND
        jsonb_typeof(options -> 'B') = 'string' AND
        jsonb_typeof(options -> 'C') = 'string' AND
        jsonb_typeof(options -> 'D') = 'string'
    )
);

-- ============================================================
-- NATIJALAR VA DAVOMAT
-- ============================================================

CREATE TABLE submissions (
    id              BIGSERIAL PRIMARY KEY,
    user_id         BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    test_id         INTEGER NOT NULL REFERENCES tests(id) ON DELETE CASCADE,
    answers         TEXT NOT NULL,
    score           INTEGER NOT NULL,
    total_q         INTEGER NOT NULL,
    percent         NUMERIC(5,2) NOT NULL,
    time_spent_s    INTEGER,
    topic_results   JSONB NOT NULL DEFAULT '{}'::jsonb,
    source          TEXT NOT NULL DEFAULT 'web',
    started_at      TIMESTAMPTZ,
    submitted_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_submissions_answers CHECK (answers ~ '^[ABCD]+$'),
    CONSTRAINT ck_submissions_score CHECK (score >= 0),
    CONSTRAINT ck_submissions_total_q CHECK (total_q > 0),
    CONSTRAINT ck_submissions_percent CHECK (percent BETWEEN 0 AND 100),
    CONSTRAINT ck_submissions_time CHECK (time_spent_s IS NULL OR time_spent_s >= 0),
    CONSTRAINT ck_submissions_source CHECK (source IN ('telegram', 'web', 'admin')),
    -- TZ'dagi noto'g'ri UNIQUE emas: bitta user bitta testni faqat bir marta topshiradi.
    CONSTRAINT uq_submissions_user_test UNIQUE (user_id, test_id)
);

CREATE TABLE attendance (
    user_id     BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    course_id   INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    day         INTEGER NOT NULL,
    marked_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, course_id, day),
    CONSTRAINT ck_attendance_day CHECK (day > 0)
);

-- ============================================================
-- XABARLAR, ESLATMALAR VA SAVOL-JAVOB
-- ============================================================

CREATE TABLE scheduled_posts (
    id              SERIAL PRIMARY KEY,
    course_id       INTEGER REFERENCES courses(id) ON DELETE CASCADE,
    chat_id         BIGINT,
    audience        TEXT NOT NULL DEFAULT 'all',
    text            TEXT NOT NULL,
    run_at          TIMESTAMPTZ NOT NULL,
    status          TEXT NOT NULL DEFAULT 'queued',
    attempts        INTEGER NOT NULL DEFAULT 0,
    next_retry_at   TIMESTAMPTZ,
    sent_at         TIMESTAMPTZ,
    error           TEXT,
    created_by      BIGINT REFERENCES users(id) ON DELETE SET NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_scheduled_posts_audience CHECK (
        audience IN ('all', 'registered', 'not_submitted', 'admins')
    ),
    CONSTRAINT ck_scheduled_posts_status CHECK (
        status IN ('queued', 'sending', 'sent', 'failed', 'cancelled')
    ),
    CONSTRAINT ck_scheduled_posts_attempts CHECK (attempts >= 0)
);

CREATE TABLE notification_deliveries (
    id                  BIGSERIAL PRIMARY KEY,
    scheduled_post_id   INTEGER NOT NULL REFERENCES scheduled_posts(id) ON DELETE CASCADE,
    user_id             BIGINT REFERENCES users(id) ON DELETE CASCADE,
    chat_id             BIGINT NOT NULL,
    run_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    status              TEXT NOT NULL DEFAULT 'queued',
    attempts            INTEGER NOT NULL DEFAULT 0,
    next_retry_at       TIMESTAMPTZ,
    sent_at             TIMESTAMPTZ,
    error               TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_notification_deliveries_status CHECK (
        status IN ('queued', 'sending', 'sent', 'failed', 'skipped')
    ),
    CONSTRAINT ck_notification_deliveries_attempts CHECK (attempts >= 0)
);

CREATE UNIQUE INDEX uq_notification_deliveries_post_chat
    ON notification_deliveries(scheduled_post_id, chat_id);

CREATE TABLE question_threads (
    id                      BIGSERIAL PRIMARY KEY,
    user_id                 BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    course_id               INTEGER REFERENCES courses(id) ON DELETE SET NULL,
    text                    TEXT NOT NULL,
    status                  TEXT NOT NULL DEFAULT 'open',
    assigned_admin_id       BIGINT REFERENCES users(id) ON DELETE SET NULL,
    last_admin_reminder_at  TIMESTAMPTZ,
    answered_at             TIMESTAMPTZ,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_question_threads_status CHECK (status IN ('open', 'answered', 'closed'))
);

CREATE TABLE question_messages (
    id              BIGSERIAL PRIMARY KEY,
    thread_id       BIGINT NOT NULL REFERENCES question_threads(id) ON DELETE CASCADE,
    author_user_id  BIGINT REFERENCES users(id) ON DELETE SET NULL,
    direction       TEXT NOT NULL,
    text            TEXT NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_question_messages_direction CHECK (
        direction IN ('user_to_admin', 'admin_to_user', 'system')
    )
);

-- ============================================================
-- LOG VA TIZIM SOZLAMALARI
-- ============================================================

CREATE TABLE events (
    id          BIGSERIAL PRIMARY KEY,
    user_id     BIGINT REFERENCES users(id) ON DELETE SET NULL,
    event_type  TEXT NOT NULL,
    payload     JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE system_settings (
    key         TEXT PRIMARY KEY,
    value       JSONB NOT NULL,
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- INDEKSLAR
-- ============================================================

CREATE INDEX idx_users_phone ON users(phone);
CREATE INDEX idx_users_role ON users(role);
CREATE INDEX idx_users_grade ON users(grade);
CREATE INDEX idx_users_registered_at ON users(registered_at DESC);

CREATE INDEX idx_auth_otps_phone ON auth_otps(phone, created_at DESC);
CREATE INDEX idx_auth_otps_expires ON auth_otps(expires_at) WHERE consumed_at IS NULL;
CREATE INDEX idx_auth_tokens_user ON auth_tokens(user_id);
CREATE INDEX idx_auth_tokens_expires ON auth_tokens(expires_at) WHERE revoked_at IS NULL;

CREATE INDEX idx_topics_sort ON topics(sort_order);
CREATE INDEX idx_tests_course_day ON tests(course_id, day);
CREATE INDEX idx_tests_open ON tests(is_open, opens_at, closes_at);
CREATE INDEX idx_test_questions_topic ON test_questions(topic_id);
CREATE INDEX idx_questions_test ON questions(test_id, q_no);

CREATE INDEX idx_submissions_user ON submissions(user_id);
CREATE INDEX idx_submissions_test ON submissions(test_id);
CREATE INDEX idx_submissions_test_rank ON submissions(test_id, score DESC, submitted_at ASC);
CREATE INDEX idx_submissions_submitted_at ON submissions(submitted_at DESC);
CREATE INDEX idx_attendance_course_day ON attendance(course_id, day);

CREATE INDEX idx_scheduled_due ON scheduled_posts(run_at)
    WHERE status = 'queued';
CREATE INDEX idx_notification_due ON notification_deliveries(run_at)
    WHERE status = 'queued';

CREATE INDEX idx_question_threads_user ON question_threads(user_id, created_at DESC);
CREATE INDEX idx_question_threads_status ON question_threads(status, created_at);
CREATE INDEX idx_question_messages_thread ON question_messages(thread_id, created_at);

CREATE INDEX idx_events_created ON events(created_at DESC);
CREATE INDEX idx_events_user ON events(user_id, created_at DESC);
CREATE INDEX idx_events_type ON events(event_type, created_at DESC);

-- ============================================================
-- TRIGGER'LAR
-- ============================================================

CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_courses_updated_at
    BEFORE UPDATE ON courses
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_user_settings_updated_at
    BEFORE UPDATE ON user_settings
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_user_fsm_states_updated_at
    BEFORE UPDATE ON user_fsm_states
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_user_rate_limits_updated_at
    BEFORE UPDATE ON user_rate_limits
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_topics_updated_at
    BEFORE UPDATE ON topics
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_tests_updated_at
    BEFORE UPDATE ON tests
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_questions_updated_at
    BEFORE UPDATE ON questions
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_scheduled_posts_updated_at
    BEFORE UPDATE ON scheduled_posts
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_question_threads_updated_at
    BEFORE UPDATE ON question_threads
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_system_settings_updated_at
    BEFORE UPDATE ON system_settings
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- Savol raqami testdagi savollar sonidan tashqarida bo'lmasligi kerak.
CREATE OR REPLACE FUNCTION validate_question_number()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_total_q INTEGER;
BEGIN
    SELECT total_q INTO v_total_q FROM tests WHERE id = NEW.test_id;
    IF v_total_q IS NULL THEN
        RAISE EXCEPTION 'Test topilmadi: %', NEW.test_id;
    END IF;
    IF NEW.q_no < 1 OR NEW.q_no > v_total_q THEN
        RAISE EXCEPTION 'Savol raqami 1..% oralig‘ida bo‘lishi kerak', v_total_q;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_test_questions_number
    BEFORE INSERT OR UPDATE OF test_id, q_no ON test_questions
    FOR EACH ROW EXECUTE FUNCTION validate_question_number();

CREATE TRIGGER trg_questions_number
    BEFORE INSERT OR UPDATE OF test_id, q_no ON questions
    FOR EACH ROW EXECUTE FUNCTION validate_question_number();

-- Submission uzunligi, ball va testdagi savollar soni bir-biriga mos bo'lsin.
CREATE OR REPLACE FUNCTION validate_submission()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_total_q INTEGER;
BEGIN
    SELECT total_q INTO v_total_q FROM tests WHERE id = NEW.test_id;
    IF v_total_q IS NULL THEN
        RAISE EXCEPTION 'Test topilmadi: %', NEW.test_id;
    END IF;
    IF NEW.total_q <> v_total_q THEN
        RAISE EXCEPTION 'Submission.total_q testdagi qiymatga mos emas';
    END IF;
    IF char_length(NEW.answers) <> v_total_q THEN
        RAISE EXCEPTION 'Javoblar soni % ta bo‘lishi kerak', v_total_q;
    END IF;
    IF NEW.score < 0 OR NEW.score > v_total_q THEN
        RAISE EXCEPTION 'Ball 0..% oralig‘ida bo‘lishi kerak', v_total_q;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_submissions_validate
    BEFORE INSERT OR UPDATE ON submissions
    FOR EACH ROW EXECUTE FUNCTION validate_submission();

-- ============================================================
-- BOSHLANG'ICH MA'LUMOT
-- ============================================================

INSERT INTO courses (slug, title, title_uz, starts_on, ends_on, is_active)
VALUES (
    'ilmzor-marafon-2026',
    'Aqldor Marathon',
    'Aqldor marafoni',
    DATE '2026-12-14',
    DATE '2026-12-18',
    TRUE
)
ON CONFLICT (slug) DO NOTHING;

COMMIT;
