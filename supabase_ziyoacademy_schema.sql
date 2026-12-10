-- Aqldor: foydalanuvchi va xavfsiz web kirish.
BEGIN;

CREATE TABLE IF NOT EXISTS academy_schema_migrations (
    version TEXT PRIMARY KEY,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS academy_users (
    id BIGSERIAL PRIMARY KEY,
    telegram_id BIGINT NOT NULL UNIQUE,
    full_name TEXT NOT NULL CHECK (char_length(trim(full_name)) BETWEEN 2 AND 150),
    phone TEXT,
    role TEXT NOT NULL DEFAULT 'student' CHECK (role IN ('student', 'teacher', 'admin', 'superadmin')),
    is_blocked BOOLEAN NOT NULL DEFAULT FALSE,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(metadata) = 'object'),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_login_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS ix_academy_users_phone ON academy_users(phone);
CREATE INDEX IF NOT EXISTS ix_academy_users_role ON academy_users(role);

CREATE TABLE IF NOT EXISTS academy_web_login_tokens (
    token_hash TEXT PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES academy_users(id) ON DELETE CASCADE,
    expires_at TIMESTAMPTZ NOT NULL,
    used_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_academy_login_expiry
    ON academy_web_login_tokens(expires_at, used_at);

CREATE TABLE IF NOT EXISTS academy_web_sessions (
    token_hash TEXT PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES academy_users(id) ON DELETE CASCADE,
    expires_at TIMESTAMPTZ NOT NULL,
    revoked_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_academy_sessions_expiry
    ON academy_web_sessions(expires_at, revoked_at);

INSERT INTO academy_schema_migrations(version) VALUES ('001_initial')
ON CONFLICT (version) DO NOTHING;
COMMIT;
-- Aqldor: Supabase API orqali jadvallarga himoya.
-- Backend to'g'ridan-to'g'ri PostgreSQL ulanishidan foydalanadi va RLS'ni
-- chetlab o'tadi. anon/authenticated rollarga hech qanday ochiq policy yo'q.

BEGIN;

INSERT INTO academy_schema_migrations(version) VALUES ('002_rls_security')
ON CONFLICT (version) DO NOTHING;

ALTER TABLE academy_users ENABLE ROW LEVEL SECURITY;
ALTER TABLE academy_web_login_tokens ENABLE ROW LEVEL SECURITY;
ALTER TABLE academy_web_sessions ENABLE ROW LEVEL SECURITY;

-- Eski policy'lar qolgan bo'lsa, ular orqali ma'lumot oqib ketmasin.
DROP POLICY IF EXISTS "public_read" ON academy_users;
DROP POLICY IF EXISTS "user_read_own" ON academy_users;
DROP POLICY IF EXISTS "public_read" ON academy_web_login_tokens;
DROP POLICY IF EXISTS "public_read" ON academy_web_sessions;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
        EXECUTE 'REVOKE ALL ON academy_users FROM anon';
        EXECUTE 'REVOKE ALL ON academy_web_login_tokens FROM anon';
        EXECUTE 'REVOKE ALL ON academy_web_sessions FROM anon';
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
        EXECUTE 'REVOKE ALL ON academy_users FROM authenticated';
        EXECUTE 'REVOKE ALL ON academy_web_login_tokens FROM authenticated';
        EXECUTE 'REVOKE ALL ON academy_web_sessions FROM authenticated';
    END IF;
END;
$$;

COMMIT;
-- Aqldor: dars urinishlari, progress va buyurtmalar.

BEGIN;

INSERT INTO academy_schema_migrations(version) VALUES ('003_learning')
ON CONFLICT (version) DO NOTHING;

CREATE TABLE IF NOT EXISTS academy_lesson_attempts (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES academy_users(id) ON DELETE CASCADE,
    lesson_slug TEXT NOT NULL,
    score INTEGER NOT NULL CHECK (score >= 0),
    total INTEGER NOT NULL CHECK (total > 0),
    answers JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS academy_lesson_progress (
    user_id BIGINT NOT NULL REFERENCES academy_users(id) ON DELETE CASCADE,
    lesson_slug TEXT NOT NULL,
    best_score INTEGER NOT NULL DEFAULT 0 CHECK (best_score >= 0),
    attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0),
    completed BOOLEAN NOT NULL DEFAULT FALSE,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, lesson_slug)
);

CREATE TABLE IF NOT EXISTS academy_orders (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES academy_users(id) ON DELETE CASCADE,
    item_type TEXT NOT NULL CHECK (item_type IN ('book', 'course')),
    item_slug TEXT NOT NULL,
    item_title TEXT NOT NULL,
    amount INTEGER NOT NULL CHECK (amount >= 0),
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'confirmed', 'rejected', 'cancelled')),
    phone TEXT,
    note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_academy_attempts_user_created
    ON academy_lesson_attempts(user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS ix_academy_attempts_lesson
    ON academy_lesson_attempts(lesson_slug);
CREATE INDEX IF NOT EXISTS ix_academy_orders_user_created
    ON academy_orders(user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS ix_academy_orders_status
    ON academy_orders(status, created_at DESC);

ALTER TABLE academy_lesson_attempts ENABLE ROW LEVEL SECURITY;
ALTER TABLE academy_lesson_progress ENABLE ROW LEVEL SECURITY;
ALTER TABLE academy_orders ENABLE ROW LEVEL SECURITY;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
        EXECUTE 'REVOKE ALL ON academy_lesson_attempts FROM anon';
        EXECUTE 'REVOKE ALL ON academy_lesson_progress FROM anon';
        EXECUTE 'REVOKE ALL ON academy_orders FROM anon';
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
        EXECUTE 'REVOKE ALL ON academy_lesson_attempts FROM authenticated';
        EXECUTE 'REVOKE ALL ON academy_lesson_progress FROM authenticated';
        EXECUTE 'REVOKE ALL ON academy_orders FROM authenticated';
    END IF;
END;
$$;

COMMIT;

-- ===== Platform extension: 004 =====
-- Aqldor: dizayn, reklama, qo‘shimcha fan/test/kitob va media boshqaruvi.

INSERT INTO academy_schema_migrations(version) VALUES ('004_platform')
ON CONFLICT (version) DO NOTHING;

CREATE TABLE IF NOT EXISTS academy_site_state (
    id INTEGER PRIMARY KEY DEFAULT 1 CHECK (id = 1),
    data JSONB NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(data) = 'object'),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS academy_media (
    key TEXT PRIMARY KEY,
    mime TEXT NOT NULL,
    data TEXT NOT NULL,
    created_by BIGINT REFERENCES academy_users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS academy_admin_actions (
    id BIGSERIAL PRIMARY KEY,
    admin_id BIGINT REFERENCES academy_users(id) ON DELETE SET NULL,
    action TEXT NOT NULL,
    detail JSONB NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(detail) = 'object'),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_academy_admin_actions_created
    ON academy_admin_actions(created_at DESC);

ALTER TABLE academy_lesson_attempts ALTER COLUMN lesson_slug TYPE TEXT;

ALTER TABLE academy_users DROP CONSTRAINT IF EXISTS academy_users_role_check;
ALTER TABLE academy_users ADD CONSTRAINT academy_users_role_check
    CHECK (role IN ('student', 'teacher', 'admin', 'superadmin'));

ALTER TABLE academy_site_state ENABLE ROW LEVEL SECURITY;
ALTER TABLE academy_media ENABLE ROW LEVEL SECURITY;
ALTER TABLE academy_admin_actions ENABLE ROW LEVEL SECURITY;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
        EXECUTE 'REVOKE ALL ON academy_site_state FROM anon';
        EXECUTE 'REVOKE ALL ON academy_media FROM anon';
        EXECUTE 'REVOKE ALL ON academy_admin_actions FROM anon';
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
        EXECUTE 'REVOKE ALL ON academy_site_state FROM authenticated';
        EXECUTE 'REVOKE ALL ON academy_media FROM authenticated';
        EXECUTE 'REVOKE ALL ON academy_admin_actions FROM authenticated';
    END IF;
END;
$$;


