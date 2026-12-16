# Wdrożenie produkcyjne (VPS + Docker Compose + Caddy)

Ogólna instrukcja, bez adresów naszej infrastruktury. Plan i decyzje: `docs/reaktywacja-ovh.md` (lokalnie).

## Co jest w repo

| Plik | Po co |
|---|---|
| `docker-compose.prod.yml` | `db` (Postgres 16), `backend` (gunicorn), `frontend` (Next.js) — porty tylko na `127.0.0.1`, limity pamięci/CPU, system plików tylko do odczytu w aplikacjach |
| `deploy/env.prod.example` | wzór `.env` obok compose (sekrety tylko na serwerze, `chmod 600`) |
| `deploy/Caddyfile.example` | reverse proxy z HTTPS: `/api`, `/admin`, `/static`, `/sitemap.xml` → backend; `/media` z dysku; reszta → frontend |
| `deploy/grill-fixture-statuses.{service,timer}` | `update_fixture_statuses` co 5 min (systemd na hoście) |
| `.github/workflows/ci.yml` | testy + build i publikacja obrazów `ghcr.io/barrakz/grill-ekstraklasa-{backend,frontend}` (`latest` z `main`, `sha-<commit>`) |
| `.github/workflows/deploy.yml` | szkielet ręcznego deployu (do dopięcia) |

Na serwerze **nie budujemy** obrazów (build Next.js potrzebuje dużo RAM) — tylko `pull`.
Adres strony jest wkompilowany w obraz frontendu: zmienna repozytorium GitHub `SITE_URL` (Settings → Variables).

## Pierwsze uruchomienie

```bash
# katalog aplikacji: docker-compose.prod.yml + .env (+ katalog media)
cp deploy/env.prod.example .env && chmod 600 .env     # uzupełnij: porty, hasła, SECRET_KEY, domena
mkdir -p media && sudo chown 10001:10001 media        # uid użytkownika w obrazie backendu
docker compose -f docker-compose.prod.yml pull
docker compose -f docker-compose.prod.yml up -d       # backend robi migrate przy starcie (MIGRATE_ON_START=1)
docker compose -f docker-compose.prod.yml exec backend python manage.py createsuperuser
```

Caddy: dołącz `deploy/Caddyfile.example` z ustawionymi `SITE_ADDRESS`, `BACKEND_PORT`, `FRONTEND_PORT`,
`MEDIA_DIR` (absolutna ścieżka do katalogu media; Caddy musi mieć prawo odczytu).

Timer meczowy: skopiuj `deploy/grill-fixture-statuses.*` do `/etc/systemd/system/`, podmień `KATALOG_APLIKACJI`,
`systemctl enable --now grill-fixture-statuses.timer`.

## Aktualizacja i wycofanie

```bash
docker compose -f docker-compose.prod.yml pull && docker compose -f docker-compose.prod.yml up -d
# wycofanie: IMAGE_TAG=sha-<poprzedni commit> w .env, potem pull + up -d
```

## Kopie zapasowe

```bash
docker compose -f docker-compose.prod.yml exec -T db sh -c 'pg_dump -Fc -U "$POSTGRES_USER" "$POSTGRES_DB"' > grill-$(date +%F).dump
tar czf media-$(date +%F).tgz media/
```

Codziennie, szyfrowane, retencja 14 dni, kopia poza serwerem; raz na kwartał próba odtworzenia na czystej bazie.

## Kadry zawodników

```bash
docker compose -f docker-compose.prod.yml exec backend python manage.py import_players --dry-run   # podgląd
docker compose -f docker-compose.prod.yml exec backend python manage.py import_players widzew   # plik z obrazu (backend/data)
docker compose -f docker-compose.prod.yml exec -T backend python manage.py import_players - < kadra.json   # plik z serwera
```

Import nie kasuje: zawodnicy klubu spoza pliku dostają `is_active=False` (oceny i komentarze zostają).
