#!/bin/sh
# Opcjonalnie migracje przed startem (MIGRATE_ON_START=1), potem właściwa komenda (gunicorn, manage.py ...).
set -e
if [ "${MIGRATE_ON_START:-0}" = "1" ]; then
  python manage.py migrate --noinput
fi
exec "$@"
