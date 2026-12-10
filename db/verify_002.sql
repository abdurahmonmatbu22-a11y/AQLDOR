-- Aqldor 002-migratsiyasi verifikatsiyasi.
-- Ishlatish: psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f db/verify_002.sql

DO $$
BEGIN
    IF (SELECT count(*) FROM schema_migrations WHERE version IN ('001_initial', '002_test_engine_hardening')) <> 2 THEN
        RAISE EXCEPTION 'Migratsiya versiyalari to‘liq emas';
    END IF;
END;
$$;

-- Kursga yozilish statusi.
DO $$
BEGIN
    BEGIN
        INSERT INTO user_courses (user_id, course_id, status)
        VALUES (
            (SELECT id FROM users WHERE telegram_id = 900003),
            1,
            'invalid'
        );
        RAISE EXCEPTION 'user_courses status check ishlamadi';
    EXCEPTION WHEN check_violation THEN
        NULL;
    END;
END;
$$;

INSERT INTO user_courses (user_id, course_id, status)
VALUES (
    (SELECT id FROM users WHERE telegram_id = 900003),
    1,
    'active'
)
ON CONFLICT (user_id, course_id) DO NOTHING;

-- Test attempt yaratish.
INSERT INTO test_attempts (user_id, test_id, expires_at, answers_draft)
VALUES (
    (SELECT id FROM users WHERE telegram_id = 900003),
    (SELECT id FROM tests WHERE title = 'Verifikatsiya testi'),
    NOW() + INTERVAL '45 minutes',
    '{"1":"A"}'::jsonb
);

-- Bitta user bitta test uchun faqat bitta attempt.
DO $$
BEGIN
    BEGIN
        INSERT INTO test_attempts (user_id, test_id, expires_at)
        VALUES (
            (SELECT id FROM users WHERE telegram_id = 900003),
            (SELECT id FROM tests WHERE title = 'Verifikatsiya testi'),
            NOW() + INTERVAL '45 minutes'
        );
        RAISE EXCEPTION 'test_attempts unique ishlamadi';
    EXCEPTION WHEN unique_violation THEN
        NULL;
    END;
END;
$$;

-- Attempt draft faqat object bo'lsin.
DO $$
BEGIN
    BEGIN
        INSERT INTO test_attempts (user_id, test_id, expires_at, answers_draft)
        VALUES (
            (SELECT id FROM users WHERE telegram_id = 900004),
            (SELECT id FROM tests WHERE title = 'Verifikatsiya testi'),
            NOW() + INTERVAL '45 minutes',
            '["A"]'::jsonb
        );
        RAISE EXCEPTION 'test_attempts draft check ishlamadi';
    EXCEPTION WHEN check_violation THEN
        NULL;
    END;
END;
$$;

-- Attempt muddati started_at dan keyin bo'lishi kerak.
DO $$
BEGIN
    BEGIN
        INSERT INTO test_attempts (user_id, test_id, started_at, expires_at)
        VALUES (
            (SELECT id FROM users WHERE telegram_id = 900004),
            (SELECT id FROM tests WHERE title = 'Verifikatsiya testi'),
            NOW(),
            NOW() - INTERVAL '1 minute'
        );
        RAISE EXCEPTION 'test_attempts expiry check ishlamadi';
    EXCEPTION WHEN check_violation THEN
        NULL;
    END;
END;
$$;

-- Noto'g'ri ball qabul qilinmasin.
INSERT INTO users (telegram_id, full_name)
VALUES (900005, 'Test Ball');

DO $$
DECLARE
    v_failed BOOLEAN := FALSE;
BEGIN
    BEGIN
        INSERT INTO submissions (user_id, test_id, answers, score, total_q, percent, source)
        VALUES (
            (SELECT id FROM users WHERE telegram_id = 900005),
            (SELECT id FROM tests WHERE title = 'Verifikatsiya testi'),
            'AAAA', 3, 4, 75.00, 'web'
        );
    EXCEPTION WHEN raise_exception THEN
        v_failed := TRUE;
    END;

    IF NOT v_failed THEN
        RAISE EXCEPTION 'validate_submission score check ishlamadi';
    END IF;
END;
$$;

-- Noto'g'ri foiz qabul qilinmasin.
DO $$
DECLARE
    v_failed BOOLEAN := FALSE;
BEGIN
    BEGIN
        INSERT INTO submissions (user_id, test_id, answers, score, total_q, percent, source)
        VALUES (
            (SELECT id FROM users WHERE telegram_id = 900005),
            (SELECT id FROM tests WHERE title = 'Verifikatsiya testi'),
            'AAAA', 4, 4, 75.00, 'web'
        );
    EXCEPTION WHEN raise_exception THEN
        v_failed := TRUE;
    END;

    IF NOT v_failed THEN
        RAISE EXCEPTION 'validate_submission percent check ishlamadi';
    END IF;
END;
$$;

-- Savol kaliti test kalitiga mos bo'lishi kerak.
DO $$
DECLARE
    v_failed BOOLEAN := FALSE;
BEGIN
    BEGIN
        UPDATE questions
        SET correct_answer = 'B'
        WHERE test_id = (SELECT id FROM tests WHERE title = 'Verifikatsiya testi')
          AND q_no = 1;
    EXCEPTION WHEN raise_exception THEN
        v_failed := TRUE;
    END;

    IF NOT v_failed THEN
        RAISE EXCEPTION 'validate_question_answer_key trigger ishlamadi';
    END IF;
END;
$$;

-- Test kalitini mavjud savollarga mos bo'lmagan holatda o'zgartirib bo'lmasin.
DO $$
DECLARE
    v_failed BOOLEAN := FALSE;
BEGIN
    BEGIN
        UPDATE tests
        SET answer_key = 'BAAA'
        WHERE title = 'Verifikatsiya testi';
    EXCEPTION WHEN raise_exception THEN
        v_failed := TRUE;
    END;

    IF NOT v_failed THEN
        RAISE EXCEPTION 'validate_test_answer_key_update trigger ishlamadi';
    END IF;
END;
$$;

-- Savollari to'liq bo'lmagan testni ochib bo'lmasin.
INSERT INTO tests (course_id, day, title, total_q, answer_key, is_open)
VALUES (1, 2, 'Yarim test', 4, 'AAAA', FALSE);

DO $$
DECLARE
    v_failed BOOLEAN := FALSE;
BEGIN
    BEGIN
        UPDATE tests SET is_open = TRUE WHERE title = 'Yarim test';
    EXCEPTION WHEN raise_exception THEN
        v_failed := TRUE;
    END;

    IF NOT v_failed THEN
        RAISE EXCEPTION 'validate_test_open trigger ishlamadi';
    END IF;
END;
$$;

-- To'liq savollari bor testni ochish mumkin.
INSERT INTO test_questions (test_id, q_no, topic_id)
SELECT id, q_no, NULL
FROM tests
CROSS JOIN generate_series(1, 4) AS q_no
WHERE title = 'Yarim test';

INSERT INTO questions (test_id, q_no, question_text, options, correct_answer)
SELECT
    id,
    q_no,
    'Test savoli ' || q_no,
    '{"A":"1","B":"2","C":"3","D":"4"}'::jsonb,
    'A'
FROM tests
CROSS JOIN generate_series(1, 4) AS q_no
WHERE title = 'Yarim test';

UPDATE tests SET is_open = TRUE WHERE title = 'Yarim test';

DO $$
BEGIN
    RAISE NOTICE 'Aqldor 002 schema verification: OK';
END;
$$;
