# Obraz produkcyjny backendu: gunicorn, użytkownik bez roota, collectstatic w buildzie.
# Bez sekretów: konfiguracja tylko ze zmiennych środowiskowych w czasie działania (env.example).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    MEDIA_ROOT=/data/media \
    STATIC_ROOT=/app/staticfiles

WORKDIR /app

COPY requirements.txt ./
RUN pip install -r requirements.txt

COPY . .

# Wartości tylko na czas collectstatic (nic się nie łączy z bazą).
RUN SECRET_KEY=collectstatic-only DB_NAME=x DB_USER=x DB_PASSWORD=x DB_HOST=x \
    python manage.py collectstatic --noinput \
 && useradd --system --uid 10001 --home-dir /nonexistent --shell /usr/sbin/nologin app \
 && mkdir -p /data/media && chown app:app /data/media \
 && chmod +x docker-entrypoint.sh

USER app
EXPOSE 8000

ENTRYPOINT ["./docker-entrypoint.sh"]
# keep-alive > 4 s (domyślny keep-alive klienta fetch w Node), inaczej SSR łapie ECONNRESET.
CMD ["gunicorn", "grill_ekstraklasa.wsgi:application", \
     "--bind", "0.0.0.0:8000", "--workers", "2", "--threads", "4", \
     "--timeout", "30", "--keep-alive", "10", "--worker-tmp-dir", "/tmp", \
     "--no-control-socket", \
     "--access-logfile", "-"]
