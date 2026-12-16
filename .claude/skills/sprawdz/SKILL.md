---
name: sprawdz
description: Pełne sprawdzenie Grill Ekstraklasa przed commitem — testy backendu (Django na jednorazowym Postgresie), zgodność migracji, lint, typy i build frontendu. Użyj przed commitem, po większej zmianie albo gdy ktoś pyta „czy wszystko przechodzi?”.
argument-hint: "[backend|frontend] (domyślnie oba)"
allowed-tools: Bash(./scripts/test-backend.sh *) Bash(./scripts/test-backend.sh) Bash(npm run lint) Bash(npm run type-check) Bash(npm run build) Bash(git status *) Bash(git diff *)
---

# Sprawdzenie przed commitem

Zakres: `$ARGUMENTS` (puste = backend i frontend). Gdy zmiany dotyczą tylko jednej części
(`git status --short`), sprawdzaj tylko ją.

## Backend (z korzenia repo)

1. Jeśli nie ma `backend/.venv`: `cd backend && uv venv -p 3.12 .venv && uv pip install -p .venv/bin/python -r requirements-dev.txt`.
2. `./scripts/test-backend.sh` — uruchamia Postgres 16 w Dockerze, testy, sprząta kontener (~1 min).
3. Z `backend/`: `DB_NAME=x DB_USER=x DB_PASSWORD=x DB_HOST=127.0.0.1 DB_PORT=1 SECRET_KEY=x .venv/bin/python manage.py makemigrations --check --dry-run`
   — nowa brakująca migracja (poza znaną `matches`/`Fixture.status`, patrz `backend/CLAUDE.md`) = błąd do naprawy.
4. Dla zmienionych plików `.py`: `.venv/bin/black --check <pliki>` i `.venv/bin/isort --check-only <pliki>`.

## Frontend (z `frontend/`)

1. Jeśli nie ma `node_modules`: `npm ci`.
2. `npm run lint` → `npm run type-check` → `npm run build`. Ostrzeżenia `no-img-element` są znane; błędy nie.

## Raport

Krótko: co uruchomione, wynik (liczba testów, OK/FAIL), pierwsze linie błędów, jeśli są.
Nie naprawiaj niczego bez prośby — tylko wskaż przyczynę i plik.
