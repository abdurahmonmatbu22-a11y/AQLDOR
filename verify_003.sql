-- 003-migratsiyasi indekslarini tekshiradi.
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE schemaname = current_schema() AND indexname = 'uq_users_verified_phone') THEN
        RAISE EXCEPTION 'uq_users_verified_phone indekslari yo‘q';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE schemaname = current_schema() AND indexname = 'idx_processed_updates_retention') THEN
        RAISE EXCEPTION 'idx_processed_updates_retention indekslari yo‘q';
    END IF;
END;
$$;

-- Qo'lda kiritilgan bir xil raqam mumkin, tasdiqlangan raqam emas.
INSERT INTO users (telegram_id, full_name, phone_normalized, phone_verified_at)
VALUES (990001, 'Manual Phone One', '+998901110011', NULL),
       (990002, 'Manual Phone Two', '+998901110011', NULL);

-- Ikki tasdiqlangan hisobda bir xil raqam bo'lmasligi kerak.
INSERT INTO users (telegram_id, full_name, phone_normalized, phone_verified_at)
VALUES (990003, 'Verified Phone One', '+998901110012', NOW());
DO $$
BEGIN
    BEGIN
        INSERT INTO users (telegram_id, full_name, phone_normalized, phone_verified_at)
        VALUES (990004, 'Verified Phone Two', '+998901110012', NOW());
        RAISE EXCEPTION 'Takroriy tasdiqlangan telefon qabul qilindi';
    EXCEPTION WHEN unique_violation THEN
        NULL;
    END;
END;
$$;

DELETE FROM users WHERE telegram_id BETWEEN 990001 AND 990004;
