-- Aqldor: dizayn, reklama, qo‘shimcha fan/test/kitob va media boshqaruvi.
BEGIN;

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

COMMIT;
