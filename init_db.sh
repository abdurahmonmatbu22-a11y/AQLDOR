#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
if [[ -z "${TEST_DATABASE_URL:-${DATABASE_URL:-}}" ]]; then
  echo "Xato: TEST_DATABASE_URL yoki DATABASE_URL belgilang." >&2
  exit 1
fi
exec "${PYTHON:-python3}" scripts/migrate.py
