# Grill Ekstraklasa — mapa projektu

Portal, na którym kibice oceniają (1–10) i komentują („grillują”) piłkarzy Ekstraklasy, także w ramach
konkretnych meczów (strony meczowe z ocenami składów). Stara domena grillekstraklasa.pl przepadła;
adres strony jest tylko w konfiguracji (`SITE_URL`, `.env` na serwerze).
**Stan (2026-12):** kod gotowy na produkcję (Docker, CI, obrazy w GHCR); wdrożenie na własny VPS w toku —
plan i decyzje w `docs/reaktywacja-ovh.md`, instrukcja wdrożenia w `deploy/README.md`.

## Stos

- `backend/` — Django 5.2 LTS + DRF, Python 3.12, PostgreSQL 16, token auth (DRF), Swagger (`drf-yasg`), media na dysku
  (wolumen), static przez WhiteNoise, odpowiedzi AI pod komentarzami (Gemini, `google-genai`, domyślnie wyłączone).
  Szczegóły: `backend/CLAUDE.md`.
- `frontend/` — Next.js 15 (App Router) + React 19 + TypeScript + Tailwind 4. Szczegóły: `frontend/CLAUDE.md`.
- Panel admina meczów i zawodników to **osobne prywatne repo** (React + Vite, projekt Lovable/Supabase),
  rozmawia z endpointami `/api/matches/admin/...` i `/api/players/...`. Tu jest tylko Django admin (`/admin/`).
- `docker-compose.yml` — tylko dev (backend `runserver` + Postgres na 5433).
- `docker-compose.prod.yml` — produkcja: `db` + `backend` (gunicorn) + `frontend` (Next standalone), obrazy z GHCR,
  porty tylko na `127.0.0.1` ze zmiennych `.env`, limity pamięci/CPU, read-only FS. Reverse proxy (Caddy):
  `/api`, `/admin`, `/static`, `/sitemap.xml` → backend, `/media` z dysku, reszta → frontend. Pliki: `deploy/`.
- `.github/workflows/ci.yml` — testy backendu (Postgres jako service), lint/typy/build/audit frontendu, build i push
  obrazów do GHCR (`latest` z `main`, `sha-<commit>`). `deploy.yml` — szkielet (tylko ręczny trigger).

## Komendy

```bash
# Backend — testy (jednorazowy Postgres w Dockerze, bez .env i AWS; ~1 min)
./scripts/test-backend.sh                 # wszystko
./scripts/test-backend.sh matches -v 2    # jedna aplikacja
# Pierwsze przygotowanie venv:
cd backend && uv venv -p 3.12 .venv && uv pip install -p .venv/bin/python -r requirements-dev.txt
# Zmiana zależności backendu: edytuj requirements.in, potem (z backend/)
uv pip compile requirements.in -o requirements.txt --python-version 3.12 && uv pip compile requirements-dev.in -o requirements-dev.txt --python-version 3.12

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
deploy/    produkcja: env.prod.example, Caddyfile.example, timer statusów meczów, README (instrukcja)
scripts/   narzędzia dev (test-backend.sh)
```

## Zasady pracy

- **Repo jest publiczne.** Żadnych sekretów, IP, nazw hostów, portów ani ścieżek naszej infrastruktury w commitach.
  Infrę opisuj ogólnie („VPS za Caddy”). Obrazy w GHCR też są publiczne — żadnych sekretów w obrazach.
- Nie czytaj `.env*` (zablokowane w `.claude/settings.json`); nazwy zmiennych są w `backend/env.example`.
- Małe, skupione zmiany. Przed commitem: testy backendu (gdy ruszasz backend) i lint + typy + build (gdy frontend).
- Nowa zmiana modelu = migracja w tym samym commicie (`makemigrations`), nie edytuj starych migracji.
- Język: UI, komunikaty i dokumentacja po polsku; identyfikatory w kodzie po angielsku.
- Commity małe, opisowe, po polsku. Pushuje i wdraża człowiek.

## Pułapki

- `import_players` nie kasuje: zawodnicy klubu spoza pliku dostają `is_active=False` (znikają z listy, profil,
  oceny i komentarze zostają). Najpierw `--dry-run`.
- Konfiguracja tylko z env: brak `SECRET_KEY` = błąd startu, `DEBUG` domyślnie False. Wzory: `backend/env.example`
  (dev), `deploy/env.prod.example` (produkcja).
- Frontend: `NEXT_PUBLIC_*` są wkompilowane w build (obraz z CI) — adres strony to build-arg `NEXT_PUBLIC_SITE_URL`
  (zmienna repo `SITE_URL`); adres backendu dla SSR to `API_INTERNAL_URL` czytany w czasie działania.
- Kontenery aplikacji mają system plików tylko do odczytu: zapis tylko do wolumenu mediów i tmpfs (`/tmp`,
  `.next/cache`). Nowy kod zapisujący pliki musi to uwzględnić.
- `docker-compose.yml` (dev) wystawia Postgresa na 5433, a backend `runserver` na 8000 — sprawdź, czy porty są wolne.
- W 2026-01/02 na EC2 dwa razy działał koparkowy malware w procesie frontendu (luki RSC w Next 15.4) —
  trzymaj Next/React na łatanych wersjach; CI blokuje high/critical w `npm audit --omit=dev`.
