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
