#!/bin/sh
set -eu
PSQL="psql -h db -U $POSTGRES_USER -d $POSTGRES_DB -v ON_ERROR_STOP=1"
psql -h db -U "$POSTGRES_USER" -d postgres -v ON_ERROR_STOP=1 -c "SELECT 1 FROM pg_database WHERE datname='ziyoacademy'" | grep -q 1 || psql -h db -U "$POSTGRES_USER" -d postgres -v ON_ERROR_STOP=1 -c "CREATE DATABASE ziyoacademy"
$PSQL -c "CREATE TABLE IF NOT EXISTS schema_migrations (version TEXT PRIMARY KEY, applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW())"
for migration in /migrations/*.sql; do
    version="$(basename "$migration" .sql)"
    count="$($PSQL -Atc "SELECT count(*) FROM schema_migrations WHERE version = '$version'")"
    if [ "$count" = "0" ]; then
        echo "Migratsiya qo'llanmoqda: $version"
        $PSQL -f "$migration"
        $PSQL -c "INSERT INTO schema_migrations (version) VALUES ('$version') ON CONFLICT DO NOTHING"
    fi
done
echo "Migratsiyalar tayyor."
