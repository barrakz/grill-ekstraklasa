# Backend — Django REST API

Python 3.11 (jak w `Dockerfile`), Django 4.2, DRF, PostgreSQL. Ustawienia: `grill_ekstraklasa/settings.py`
(`python-decouple`: zmienne środowiskowe nadpisują `backend/.env`; nazwy w `env.example`).

## Aplikacje i modele

| App | Co | Kluczowe |
|---|---|---|
| `players` | `Player` (klub, pozycja GK/DF/MF/FW, slug, zdjęcie, karta, summary AI, średnia ocen), `PlayerMedia` (GIF/tweet) | `rating_aggregates.py` przelicza średnie; sygnały kasują stare pliki ze storage |
| `clubs` | `Club` (nazwa, miasto, logo) | |
| `ratings` | `Rating` — ogólna ocena zawodnika 1–10 (user) | sygnały odświeżają `Player.average_rating` |
| `comments` | `Comment` + `likes` (M2M User) + `ai_response` | odpowiedź AI z `core/ai.py` (Gemini; bez klucza pusta) |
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
`purge_placeholder_media`, `import_players [plik]` — **patrz pułapka niżej**.

Do lokalnego `runserver`/`migrate` potrzebny jest Postgres i zmienne `DB_*` (`docker compose up` z korzenia repo
albo własny kontener); bez bazy działa tylko `manage.py test` przez skrypt.

## Konwencje

- Domyślnie DRF wymaga logowania (`IsAuthenticated`); publiczne widoki jawnie ustawiają `AllowAny`,
  admin-only `IsAdminUser`. Nowy endpoint = świadoma decyzja o uprawnieniach + test.
- `APPEND_SLASH = False`, a frontend woła adresy ze slashem na końcu — trzymaj się `.../`.
- Agregaty (średnie, liczniki) liczone sygnałami — przy masowych zmianach uruchom `recalculate_ratings`.
- Testy w `<app>/tests.py`, obok kodu. Nowa logika = test w tej samej aplikacji.

## Pułapki

- `import_players` pobiera `data/*.json`, tworzy brakujące kluby/zawodników i **usuwa zawodników spoza plików**
  (CASCADE: oceny, komentarze, media, oceny meczowe). Format JSON: `README.md` w `players/management/commands/`.
- Storage mediów to zawsze S3 (`DEFAULT_FILE_STORAGE`), a `MEDIA_URL` wskazuje stary bucket — do wymiany na dysk lokalny.
- `ALLOWED_HOSTS`, `CORS_*`, `CSRF_TRUSTED_ORIGINS` są wpisane na sztywno (stare IP EC2) — przenieść do env.
- `wait-for-postgres.sh` przed startem robi `migrate` automatycznie.
- Stan 2026-12: `makemigrations --check` wykrywa brakującą migrację `matches` (zmienione `choices` pola
  `Fixture.status`, bez zmian w schemacie SQL). Dodać świadomie osobnym commitem, zanim powstanie kolejna migracja.
- `makemigrations`/`check` bez bazy też potrzebują zmiennych `DB_*` (dowolne wartości), inaczej `decouple` rzuca błąd.
