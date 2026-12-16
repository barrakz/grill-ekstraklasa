#!/usr/bin/env bash
# Testy backendu na jednorazowym Postgresie w Dockerze (bez .env i bez AWS).
# Użycie: ./scripts/test-backend.sh [argumenty dla manage.py test, np. matches -v 2]
# Wymaga: docker, backend/.venv z requirements.txt i "setuptools<81" (drf-yasg importuje pkg_resources).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PORT="${GRILL_TEST_PG_PORT:-55499}"
NAME="grill-test-pg-$$"
PY="$ROOT/backend/.venv/bin/python"

if [ ! -x "$PY" ]; then
  echo "Brak backend/.venv. Utwórz: cd backend && uv venv -p 3.11 .venv && uv pip install -p .venv/bin/python -r requirements.txt 'setuptools<81'" >&2
  exit 1
fi

docker run -d --rm --name "$NAME" -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=grill_db \
  -p "127.0.0.1:${PORT}:5432" postgres:15 >/dev/null
trap 'docker stop "$NAME" >/dev/null 2>&1 || true' EXIT

for _ in $(seq 1 30); do
  docker exec "$NAME" pg_isready -U postgres -q && break
  sleep 1
done

cd "$ROOT/backend"
DB_NAME=grill_db DB_USER=postgres DB_PASSWORD=postgres DB_HOST=127.0.0.1 DB_PORT="$PORT" \
SECRET_KEY=test-only DEBUG=True GEMINI_API_KEY= \
  "$PY" -W ignore manage.py test --noinput "$@"
