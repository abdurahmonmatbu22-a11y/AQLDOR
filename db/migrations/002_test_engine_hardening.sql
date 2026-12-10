-- Aqldor: test engine va zaif joylarni mustahkamlash.
-- PostgreSQL 16+.

BEGIN;

-- ============================================================
-- MIGRATSIYA VERSIYALARI
-- ============================================================

CREATE TABLE IF NOT EXISTS schema_migrations (
    version     TEXT PRIMARY KEY,
    applied_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

INSERT INTO schema_migrations (version)
VALUES ('001_initial'), ('002_test_engine_hardening')
ON CONFLICT (version) DO NOTHING;

-- ============================================================
-- KURSGA YOZILISH
-- ============================================================

CREATE TABLE IF NOT EXISTS user_courses (
    user_id     BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    course_id   INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    status      TEXT NOT NULL DEFAULT 'active',
    enrolled_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, course_id),
    CONSTRAINT ck_user_courses_status CHECK (status IN ('active', 'completed', 'left'))
);

CREATE INDEX IF NOT EXISTS idx_user_courses_course
    ON user_courses(course_id, status);

-- Mavjud foydalanuvchilarni faol kursga yozamiz.
INSERT INTO user_courses (user_id, course_id)
SELECT u.id, c.id
FROM users u
CROSS JOIN courses c
WHERE c.is_active = TRUE
ON CONFLICT (user_id, course_id) DO NOTHING;

-- ============================================================
-- SERVER-SIDE TEST ATTEMPT
-- ============================================================

CREATE TABLE IF NOT EXISTS test_attempts (
    id              BIGSERIAL PRIMARY KEY,
    user_id         BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    test_id         INTEGER NOT NULL REFERENCES tests(id) ON DELETE CASCADE,
    status          TEXT NOT NULL DEFAULT 'in_progress',
    answers_draft   JSONB NOT NULL DEFAULT '{}'::jsonb,
    started_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at      TIMESTAMPTZ NOT NULL,
    submitted_at    TIMESTAMPTZ,
    last_seen_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_test_attempts_status CHECK (
        status IN ('in_progress', 'submitted', 'expired')
    ),
    CONSTRAINT ck_test_attempts_draft CHECK (jsonb_typeof(answers_draft) = 'object'),
    CONSTRAINT ck_test_attempts_expiry CHECK (expires_at > started_at),
    CONSTRAINT ck_test_attempts_submitted_at CHECK (
        status <> 'submitted' OR submitted_at IS NOT NULL
    ),
    CONSTRAINT uq_test_attempts_user_test UNIQUE (user_id, test_id)
);

CREATE INDEX IF NOT EXISTS idx_test_attempts_user
    ON test_attempts(user_id, started_at DESC);
CREATE INDEX IF NOT EXISTS idx_test_attempts_due
    ON test_attempts(expires_at)
    WHERE status = 'in_progress';

-- ============================================================
--- FOYDALANUVCHI VA SAVOL-JAVOB MAYDONLARI
-- ============================================================

ALTER TABLE users
    ADD COLUMN IF NOT EXISTS phone_normalized TEXT,
    ADD COLUMN IF NOT EXISTS phone_verified_at TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS telegram_username TEXT,
    ADD COLUMN IF NOT EXISTS blocked_reason TEXT;

CREATE INDEX IF NOT EXISTS idx_users_phone_normalized
    ON users(phone_normalized);

UPDATE users
SET phone_normalized = phone
WHERE phone ~ '^\+998[0-9]{9}$'
  AND phone_normalized IS NULL;

ALTER TABLE question_threads
    ADD COLUMN IF NOT EXISTS source_chat_id BIGINT,
    ADD COLUMN IF NOT EXISTS source_message_id BIGINT,
    ADD COLUMN IF NOT EXISTS admin_chat_id BIGINT,
    ADD COLUMN IF NOT EXISTS admin_message_id BIGINT;

CREATE INDEX IF NOT EXISTS idx_question_threads_source_message
    ON question_threads(source_chat_id, source_message_id);

-- ============================================================
-- QAYTA URINISH INDEKSLARI
-- ============================================================

CREATE INDEX IF NOT EXISTS idx_notification_retry
    ON notification_deliveries(next_retry_at)
    WHERE status = 'queued' AND next_retry_at IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_scheduled_retry
    ON scheduled_posts(next_retry_at)
    WHERE status = 'queued' AND next_retry_at IS NOT NULL;

-- ============================================================
-- BALL VA FOIZ MOSLIGI
-- ============================================================

CREATE OR REPLACE FUNCTION validate_submission()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_total_q INTEGER;
    v_answer_key TEXT;
    v_calculated_score INTEGER := 0;
    i INTEGER;
BEGIN
    SELECT total_q, answer_key
    INTO v_total_q, v_answer_key
    FROM tests
    WHERE id = NEW.test_id;

    IF v_total_q IS NULL THEN
        RAISE EXCEPTION 'Test topilmadi: %', NEW.test_id;
    END IF;

    IF NEW.total_q <> v_total_q THEN
        RAISE EXCEPTION 'Submission.total_q testdagi qiymatga mos emas';
    END IF;

    IF char_length(NEW.answers) <> v_total_q THEN
        RAISE EXCEPTION 'Javoblar soni % ta bo‘lishi kerak', v_total_q;
    END IF;

    FOR i IN 1..v_total_q LOOP
        IF substr(NEW.answers, i, 1) = substr(v_answer_key, i, 1) THEN
            v_calculated_score := v_calculated_score + 1;
        END IF;
    END LOOP;

    IF NEW.score <> v_calculated_score THEN
        RAISE EXCEPTION
            'Ball kalit bilan mos emas: hisoblangan %, yozilgan %',
            v_calculated_score, NEW.score;
    END IF;

    IF NEW.percent <> round((NEW.score::numeric / v_total_q::numeric) * 100, 2) THEN
        RAISE EXCEPTION 'Foiz ball va savollar soniga mos emas';
    END IF;

    RETURN NEW;
END;
$$;

-- ============================================================
-- SAVOL KALITI VA TEST KALITI MOSLIGI
-- ============================================================

CREATE OR REPLACE FUNCTION validate_question_answer_key()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_expected CHAR(1);
BEGIN
    SELECT substr(answer_key, NEW.q_no, 1)
    INTO v_expected
    FROM tests
    WHERE id = NEW.test_id;

    IF v_expected IS NULL THEN
        RAISE EXCEPTION 'Test kaliti topilmadi: %', NEW.test_id;
    END IF;

    IF NEW.correct_answer <> v_expected THEN
        RAISE EXCEPTION
            'Savol kaliti test kaliti bilan mos emas: savol %, kutilgan %, berilgan %',
            NEW.q_no, v_expected, NEW.correct_answer;
    END IF;

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_questions_answer_key ON questions;
CREATE TRIGGER trg_questions_answer_key
    BEFORE INSERT OR UPDATE OF test_id, q_no, correct_answer ON questions
    FOR EACH ROW EXECUTE FUNCTION validate_question_answer_key();

CREATE OR REPLACE FUNCTION validate_test_answer_key_update()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.answer_key IS DISTINCT FROM OLD.answer_key
       OR NEW.total_q IS DISTINCT FROM OLD.total_q THEN
        IF EXISTS (
            SELECT 1
            FROM questions q
            WHERE q.test_id = NEW.id
              AND (
                  q.q_no > NEW.total_q
                  OR q.correct_answer <> substr(NEW.answer_key, q.q_no, 1)
              )
        ) THEN
            RAISE EXCEPTION 'Test kaliti mavjud savollar kaliti bilan mos emas';
        END IF;
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_tests_answer_key_update ON tests;
CREATE TRIGGER trg_tests_answer_key_update
    BEFORE UPDATE OF answer_key, total_q ON tests
    FOR EACH ROW EXECUTE FUNCTION validate_test_answer_key_update();

-- Test ochilishidan oldin barcha savollar to'liq bo'lishi shart.
CREATE OR REPLACE FUNCTION validate_test_open()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_question_count INTEGER;
    v_mapping_count INTEGER;
BEGIN
    IF NEW.is_open THEN
        IF TG_OP = 'UPDATE' AND OLD.is_open THEN
            RETURN NEW;
        END IF;

        SELECT count(*) INTO v_question_count
        FROM questions
        WHERE test_id = NEW.id;

        SELECT count(*) INTO v_mapping_count
        FROM test_questions
        WHERE test_id = NEW.id;

        IF v_question_count <> NEW.total_q OR v_mapping_count <> NEW.total_q THEN
            RAISE EXCEPTION
                'Test ochilishidan oldin barcha savollar bo‘lishi kerak: kerak %, savol %, mapping %',
                NEW.total_q, v_question_count, v_mapping_count;
        END IF;
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_tests_validate_open ON tests;
CREATE TRIGGER trg_tests_validate_open
    BEFORE INSERT OR UPDATE OF is_open ON tests
    FOR EACH ROW EXECUTE FUNCTION validate_test_open();

-- ============================================================
-- UPDATED_AT TRIGGERLARI
-- ============================================================

DROP TRIGGER IF EXISTS trg_user_courses_updated_at ON user_courses;
CREATE TRIGGER trg_user_courses_updated_at
    BEFORE UPDATE ON user_courses
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

DROP TRIGGER IF EXISTS trg_test_attempts_updated_at ON test_attempts;
CREATE TRIGGER trg_test_attempts_updated_at
    BEFORE UPDATE ON test_attempts
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

COMMIT;
