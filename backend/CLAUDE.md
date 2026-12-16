# Backend — Django REST API

Python 3.12 (jak w `Dockerfile`), Django 5.2 LTS, DRF, PostgreSQL 16. Ustawienia: `grill_ekstraklasa/settings.py`
(`python-decouple`: zmienne środowiskowe nadpisują `backend/.env`; nazwy w `env.example`).

## Aplikacje i modele

| App | Co | Kluczowe |
|---|---|---|
| `players` | `Player` (klub, pozycja GK/DF/MF/FW, slug, zdjęcie, karta, summary AI, średnia ocen, `is_active`), `PlayerMedia` (GIF/tweet) | `rating_aggregates.py` przelicza średnie; sygnały kasują stare pliki ze storage |
| `clubs` | `Club` (nazwa, miasto, logo) | |
| `ratings` | `Rating` — ogólna ocena zawodnika 1–10 (user) | sygnały odświeżają `Player.average_rating` |
| `comments` | `Comment` + `likes` (M2M User) + `ai_response` | odpowiedź AI z `core/ai.py` (Gemini przez `google-genai`; tylko z `AI_COMMENT_REPLIES_ENABLED` i kluczem) |
| `matches` | `Season`, `Round`, `Fixture` (statusy draft→…→archived), `FixturePlayer` (skład), `FixtureRating` (user **lub** `session_key`), `ClubAlias`/`PlayerAlias` | import terminarza i składów z JSON w `services.py`, publiczne statusy w `views.PUBLIC_FIXTURE_STATUSES` |
| `core` | logowanie/rejestracja (token), strona główna API: dramaty tygodnia, najniższe oceny live, najnowsze media/karty | |
| `chat` | szkic, URL-e wyłączone | nie rozwijać bez decyzji |

Użytkownicy: wbudowany `django.contrib.auth.User` + `rest_framework.authtoken`.

## Komendy (z katalogu `backend/`)

```bash
../scripts/test-backend.sh [app]          # testy (Django TestCase, baza Postgres w Dockerze)
.venv/bin/python manage.py makemigrations --check --dry-run   # czy modele i migracje są zgodne
.venv/bin/black --check . && .venv/bin/isort --check-only .   # formatowanie (kod nie jest jeszcze w pełni sformatowany — formatuj tylko pliki, które zmieniasz)
```

Komendy zarządzające (`manage.py`): `seed_demo_data` (dane demo do dev), `update_fixture_statuses`
(cron co 5 min: live/finished/archived), `recalculate_ratings`, `generate_player_slugs`,
`purge_placeholder_media`, `import_players [plik|-] [--dry-run] [--data-dir]` (synchronizacja kadr, bez kasowania).

Obraz produkcyjny: `Dockerfile` (gunicorn, użytkownik `app` uid 10001, collectstatic w buildzie,
`docker-entrypoint.sh` robi `migrate` przy `MIGRATE_ON_START=1`). Zależności: edytuj `requirements.in`,
przypięte `requirements.txt` generuje `uv pip compile` (komenda w głównym `CLAUDE.md`).

Do lokalnego `runserver`/`migrate` potrzebny jest Postgres i zmienne `DB_*` (`docker compose up` z korzenia repo
albo własny kontener); bez bazy działa tylko `manage.py test` przez skrypt.

## Konwencje

- Domyślnie DRF wymaga logowania (`IsAuthenticated`); publiczne widoki jawnie ustawiają `AllowAny`,
  admin-only `IsAdminUser`. Nowy endpoint = świadoma decyzja o uprawnieniach + test.
- `APPEND_SLASH = False`, a frontend woła adresy ze slashem na końcu — trzymaj się `.../`.
- Agregaty (średnie, liczniki) liczone sygnałami — przy masowych zmianach uruchom `recalculate_ratings`.
- Testy w `<app>/tests.py`, obok kodu. Nowa logika = test w tej samej aplikacji.

## Pułapki

- `import_players`: zawodnicy klubu spoza pliku dostają `is_active=False` (lista piłkarzy pokazuje tylko aktywnych,
  `?include_inactive=1` wszystkich); transfer = przeniesienie rekordu, gdy nazwa pasuje do dokładnie jednego zawodnika.
  Format JSON: `README.md` w `players/management/commands/`.
- Media: `FileSystemStorage` w `MEDIA_ROOT`; `MEDIA_URL` w produkcji absolutny (`https://domena/media/`), bo SSR
  frontendu pyta backend po sieci kontenerów. Django serwuje `/media/` tylko z `SERVE_MEDIA` (dev/test).
- `ALLOWED_HOSTS` + `INTERNAL_ALLOWED_HOSTS` (nazwy dla innych kontenerów i healthchecku, ustawia compose).
- `makemigrations`/`check` bez bazy potrzebują zmiennych `DB_*` i `SECRET_KEY` (dowolne wartości), inaczej `decouple` rzuca błąd.
