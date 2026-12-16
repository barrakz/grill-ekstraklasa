# Grill Ekstraklasa — mapa projektu

Portal, na którym kibice oceniają (1–10) i komentują („grillują”) piłkarzy Ekstraklasy, także w ramach
konkretnych meczów (strony meczowe z ocenami składów). Domena docelowa: grillekstraklasa.pl.
**Stan (2026-12):** aplikacja wyłączona po likwidacji konta AWS; trwa reaktywacja na własnym VPS —
plan i decyzje w `docs/reaktywacja-ovh.md`.

## Stos

- `backend/` — Django 4.2 + DRF, PostgreSQL 15, token auth (DRF), Swagger (`drf-yasg`), media w S3
  (`django-storages`, do wymiany), odpowiedzi AI pod komentarzami (Gemini, opcjonalne).
  Szczegóły: `backend/CLAUDE.md`.
- `frontend/` — Next.js 15 (App Router) + React 19 + TypeScript + Tailwind 4. Szczegóły: `frontend/CLAUDE.md`.
- Panel admina meczów i zawodników to **osobne prywatne repo** (React + Vite, projekt Lovable/Supabase),
  rozmawia z endpointami `/api/matches/admin/...` i `/api/players/...`. Tu jest tylko Django admin (`/admin/`).
- `docker-compose.yml` — tylko dev (backend `runserver` + Postgres). Produkcja była na EC2: gunicorn i `next start`
  pod systemd, Nginx (`/api`, `/admin`, `/sitemap.xml` → backend, reszta → frontend).
- `.github/workflows/deploy.yml` — stary deploy na EC2 przez SSH, **wyłączony** (tylko ręczny trigger; serwer nie istnieje).

## Komendy

```bash
# Backend — testy (jednorazowy Postgres w Dockerze, bez .env i AWS; ~1 min)
./scripts/test-backend.sh                 # wszystko
./scripts/test-backend.sh matches -v 2    # jedna aplikacja
# Pierwsze przygotowanie venv:
cd backend && uv venv -p 3.11 .venv && uv pip install -p .venv/bin/python -r requirements.txt "setuptools<81"

# Frontend (z katalogu frontend/)
npm ci
npm run lint && npm run type-check && npm run build   # to samo robi ./test-build.sh
npm run dev -- -p 3100   # dev; rewrites kierują /api na localhost:8000
```

Pełne sprawdzenie przed commitem: skill `/sprawdz`.

## Struktura

```
backend/   grill_ekstraklasa/ (settings, urls), core/ (auth, strona główna API, AI), players/, clubs/,
           ratings/, comments/, matches/ (mecze, składy, oceny meczowe), chat/ (wyłączony), data/ (JSON kadr)
frontend/  src/app/ — strony (players, clubs, mecze, about, contact), components/, services/, hooks/, api/ (route handlers)
docs/      notatki projektowe (folder w .gitignore — nowe pliki dodawaj `git add -f`)
scripts/   narzędzia dev (test-backend.sh)
```

## Zasady pracy

- **Repo jest publiczne.** Żadnych sekretów, IP, nazw hostów, portów ani ścieżek naszej infrastruktury w commitach.
  Infrę opisuj ogólnie („VPS za Caddy”). `settings.py` ma jeszcze stare adresy EC2 — do usunięcia przy przenosinach.
- Nie czytaj `.env*` (zablokowane w `.claude/settings.json`); nazwy zmiennych są w `backend/env.example`.
- Małe, skupione zmiany. Przed commitem: testy backendu (gdy ruszasz backend) i lint + typy + build (gdy frontend).
- Nowa zmiana modelu = migracja w tym samym commicie (`makemigrations`), nie edytuj starych migracji.
- Język: UI, komunikaty i dokumentacja po polsku; identyfikatory w kodzie po angielsku.
- Commity małe, opisowe, po polsku. Pushuje i wdraża człowiek.

## Pułapki

- `python manage.py import_players` **usuwa z bazy zawodników, których nie ma w `backend/data/*.json`**
  (kaskadowo z ocenami, komentarzami, mediami). Na bazie z historią tylko po backupie i świadomie.
- `settings.py` zawsze ustawia S3 jako storage mediów (także przy `DEBUG=True`); upload zdjęcia lokalnie bez kluczy AWS się wywali.
- `drf-yasg` 1.21.7 importuje `pkg_resources` → venv potrzebuje `setuptools<81`.
- `docker-compose.yml` wystawia Postgresa na 5433, a backend `runserver` na 8000 — sprawdź, czy porty są wolne.
- W 2026-01/02 na EC2 dwa razy działał koparkowy malware w procesie frontendu: przed publicznym startem
  zaktualizuj Next/React (`npm audit` pokazuje krytyczne podatności) i uruchamiaj frontend bez uprawnień do zapisu.
- `google-generativeai` jest wycofane (następca: `google-genai`).
