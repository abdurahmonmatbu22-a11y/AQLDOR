-- Aqldor sxema verifikatsiyasi.
-- Ishlatish: psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f db/verify.sql
-- Bu skript faqat bo'sh/test bazasida ishga tushirilishi kerak.

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM courses WHERE slug = 'ilmzor-marafon-2026') THEN
        RAISE EXCEPTION 'Boshlang‘ich kurs seed topilmadi';
    END IF;
END;
$$;

-- Rol cheklovi.
DO $$
BEGIN
    BEGIN
        INSERT INTO users (telegram_id, full_name, role)
        VALUES (900001, 'Test Rol', 'hacker');
        RAISE EXCEPTION 'users.role check ishlamadi';
    EXCEPTION WHEN check_violation THEN
        NULL;
    END;
END;
$$;

-- Sinf cheklovi.
DO $$
BEGIN
    BEGIN
        INSERT INTO users (telegram_id, full_name, grade)
        VALUES (900002, 'Test Sinf', 6);
        RAISE EXCEPTION 'users.grade check ishlamadi';
    EXCEPTION WHEN check_violation THEN
        NULL;
    END;
END;
$$;

-- Telegram ID takrorlanmasligi.
INSERT INTO users (telegram_id, full_name, phone, grade, role)
VALUES (900003, 'Test Oquvchi', '+998901110001', 9, 'student');

DO $$
BEGIN
    BEGIN
        INSERT INTO users (telegram_id, full_name)
        VALUES (900003, 'Takror Test');
        RAISE EXCEPTION 'users.telegram_id unique ishlamadi';
    EXCEPTION WHEN unique_violation THEN
        NULL;
    END;
END;
$$;

-- Asosiy verifikatsiya testi.
INSERT INTO tests (course_id, day, title, total_q, answer_key, duration_min)
VALUES (1, 1, 'Verifikatsiya testi', 4, 'AAAA', 45);

-- Test kaliti uzunligi tekshiruvi.
DO $$
BEGIN
    BEGIN
        INSERT INTO tests (course_id, day, title, total_q, answer_key)
        VALUES (1, 2, 'Notogri kalit', 4, 'AAA');
        RAISE EXCEPTION 'tests.answer_key length check ishlamadi';
    EXCEPTION WHEN check_violation THEN
        NULL;
    END;
END;
$$;

-- Test kalitidagi harflar tekshiruvi.
DO $$
BEGIN
    BEGIN
        INSERT INTO tests (course_id, day, title, total_q, answer_key)
        VALUES (1, 2, 'Notogri harf', 4, 'AAAE');
        RAISE EXCEPTION 'tests.answer_key alphabet check ishlamadi';
    EXCEPTION WHEN check_violation THEN
        NULL;
    END;
END;
$$;

-- Test ochilish/yopilish vaqti tekshiruvi.
DO $$
BEGIN
    BEGIN
        INSERT INTO tests (course_id, day, title, total_q, answer_key, opens_at, closes_at)
        VALUES (
            1, 2, 'Notogri vaqt', 4, 'AAAA',
            TIMESTAMPTZ '2026-12-14 20:00:00+05',
            TIMESTAMPTZ '2026-12-14 19:00:00+05'
        );
        RAISE EXCEPTION 'tests open window check ishlamadi';
    EXCEPTION WHEN check_violation THEN
        NULL;
    END;
END;
$$;

-- Bir kursda bir kun uchun faqat bitta test bo'lsin.
DO $$
BEGIN
    BEGIN
        INSERT INTO tests (course_id, day, title, total_q, answer_key)
        VALUES (1, 1, 'Takror test', 4, 'AAAA');
        RAISE EXCEPTION 'tests course/day unique ishlamadi';
    EXCEPTION WHEN unique_violation THEN
        NULL;
    END;
END;
$$;

-- Savol raqami test savollar sonidan tashqarida bo'lmasin.
DO $$
DECLARE
    v_failed BOOLEAN := FALSE;
BEGIN
    BEGIN
        INSERT INTO test_questions (test_id, q_no, topic_id)
        VALUES (1, 5, NULL);
    EXCEPTION WHEN raise_exception THEN
        v_failed := TRUE;
    END;
    IF NOT v_failed THEN
        RAISE EXCEPTION 'validate_question_number trigger ishlamadi';
    END IF;
END;
$$;

INSERT INTO test_questions (test_id, q_no, topic_id)
VALUES (1, 1, NULL), (1, 2, NULL), (1, 3, NULL), (1, 4, NULL);

-- Savol variantlarida A/B/C/D bo'lishi shart.
DO $$
BEGIN
    BEGIN
        INSERT INTO questions (test_id, q_no, question_text, options, correct_answer)
        VALUES (
            1, 1, 'D variant yo‘q', '{"A":"1","B":"2","C":"3"}'::jsonb, 'A'
        );
        RAISE EXCEPTION 'questions options check ishlamadi';
    EXCEPTION WHEN check_violation THEN
        NULL;
    END;
END;
$$;

INSERT INTO questions (test_id, q_no, question_text, options, correct_answer, explanation)
VALUES
    (1, 1, '1 + 1?', '{"A":"2","B":"1","C":"3","D":"4"}'::jsonb, 'A', '1+1=2'),
    (1, 2, '2 + 2?', '{"A":"3","B":"4","C":"5","D":"6"}'::jsonb, 'A', '2+2=4'),
    (1, 3, '3 + 3?', '{"A":"5","B":"6","C":"7","D":"8"}'::jsonb, 'A', '3+3=6'),
    (1, 4, '4 + 4?', '{"A":"7","B":"8","C":"9","D":"10"}'::jsonb, 'A', '4+4=8');

-- Bitta user bitta testni ikki marta topshirmasin.
INSERT INTO submissions (user_id, test_id, answers, score, total_q, percent, source)
VALUES (
    (SELECT id FROM users WHERE telegram_id = 900003),
    1, 'AAAA', 4, 4, 100.00, 'web'
);

DO $$
BEGIN
    BEGIN
        INSERT INTO submissions (user_id, test_id, answers, score, total_q, percent, source)
        VALUES (
            (SELECT id FROM users WHERE telegram_id = 900003),
            1, 'AAAA', 4, 4, 100.00, 'telegram'
        );
        RAISE EXCEPTION 'submissions user/test unique ishlamadi';
    EXCEPTION WHEN unique_violation THEN
        NULL;
    END;
END;
$$;

-- Submission javoblari soni testdagi savollar soniga teng bo'lsin.
DO $$
DECLARE
    v_failed BOOLEAN := FALSE;
BEGIN
    INSERT INTO users (telegram_id, full_name)
    VALUES (900004, 'Test Ikkinchi');

    BEGIN
        INSERT INTO submissions (user_id, test_id, answers, score, total_q, percent, source)
        VALUES (
            (SELECT id FROM users WHERE telegram_id = 900004),
            1, 'AAA', 3, 4, 75.00, 'web'
        );
    EXCEPTION WHEN raise_exception THEN
        v_failed := TRUE;
    END;

    IF NOT v_failed THEN
        RAISE EXCEPTION 'validate_submission trigger ishlamadi';
    END IF;
END;
$$;

-- Telegram update_id idempotentligi.
INSERT INTO processed_updates (update_id) VALUES (123456789);

DO $$
BEGIN
    BEGIN
        INSERT INTO processed_updates (update_id) VALUES (123456789);
        RAISE EXCEPTION 'processed_updates unique ishlamadi';
    EXCEPTION WHEN unique_violation THEN
        NULL;
    END;
END;
$$;

-- Bir post bir chatga ikki marta yuborilmasin.
INSERT INTO scheduled_posts (chat_id, audience, text, run_at)
VALUES (NULL, 'all', 'Test xabar', NOW());

INSERT INTO notification_deliveries (scheduled_post_id, user_id, chat_id, status)
VALUES (1, (SELECT id FROM users WHERE telegram_id = 900003), 900003, 'queued');

DO $$
BEGIN
    BEGIN
        INSERT INTO notification_deliveries (scheduled_post_id, user_id, chat_id, status)
        VALUES (1, (SELECT id FROM users WHERE telegram_id = 900003), 900003, 'queued');
        RAISE EXCEPTION 'notification delivery unique ishlamadi';
    EXCEPTION WHEN unique_violation THEN
        NULL;
    END;
END;
$$;

DO $$
BEGIN
    RAISE NOTICE 'Aqldor schema verification: OK';
END;
$$;
