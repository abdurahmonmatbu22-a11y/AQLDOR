-- Aqldor: hisob yaxligi va indekslar.
-- PostgreSQL 16+.

BEGIN;

INSERT INTO schema_migrations (version)
VALUES ('003_account_integrity')
ON CONFLICT (version) DO NOTHING;

-- Faqat Telegram contact orqali tasdiqlangan raqamlar unique bo'ladi.
-- Qo'lda kiritilgan raqamlar hali tasdiqlanmagan.
CREATE UNIQUE INDEX IF NOT EXISTS uq_users_verified_phone
    ON users(phone_normalized)
    WHERE phone_verified_at IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_processed_updates_retention
    ON processed_updates(processed_at);

CREATE INDEX IF NOT EXISTS idx_events_retention
    ON events(created_at);

COMMIT;
