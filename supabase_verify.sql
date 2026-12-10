-- Aqldor Supabase sxemasini tekshirish.
SELECT relname AS table_name, relrowsecurity AS rls_enabled
FROM pg_class
WHERE relnamespace = 'public'::regnamespace
  AND relkind = 'r'
  AND relname IN (
    'academy_users', 'academy_web_login_tokens', 'academy_web_sessions',
    'academy_lesson_attempts', 'academy_lesson_progress', 'academy_orders',
    'academy_site_state', 'academy_media', 'academy_admin_actions'
  )
ORDER BY relname;

SELECT version FROM academy_schema_migrations ORDER BY version;

SELECT rolname, rolsuper FROM pg_roles WHERE rolname = 'authenticated';

SELECT conname, pg_get_constraintdef(oid) AS definition
FROM pg_constraint
WHERE conrelid = 'academy_users'::regclass
  AND contype = 'c'
  AND conname LIKE '%role%';
