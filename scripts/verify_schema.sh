#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
URL="${TEST_DATABASE_URL:-${DATABASE_URL:-}}"

if [[ -z "$URL" ]]; then
  echo "Xato: TEST_DATABASE_URL yoki DATABASE_URL belgilang." >&2
  exit 1
fi

URL="${URL/postgresql+asyncpg:/postgresql:}"
URL="${URL/postgresql+psycopg:/postgresql:}"

echo "Aqldor sxemasi tekshirilmoqda..."
psql "$URL" -v ON_ERROR_STOP=1 -f "$ROOT_DIR/db/verify.sql"
psql "$URL" -v ON_ERROR_STOP=1 -f "$ROOT_DIR/db/verify_002.sql"
psql "$URL" -v ON_ERROR_STOP=1 -f "$ROOT_DIR/db/verify_003.sql"
