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
