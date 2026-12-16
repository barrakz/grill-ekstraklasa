# Reaktywacja Grill Ekstraklasa — zejście z AWS na własny VPS

Stan na 2026-12-16. Dokument ogólny (repo jest publiczne): bez adresów, portów i nazw hostów infrastruktury.

## 1. Punkt wyjścia

- Aplikacja nie działa od wiosny 2026 — konto AWS zlikwidowane razem z serwerem EC2, bazą i bucketem S3.
- Kod jest kompletny i zdrowy: 25 testów backendu przechodzi, frontend przechodzi lint, typy i build (2026-12-16).
- Ostatnie prace (03.2026): moduł meczowy (strony meczów, oceny składów, formacje), redesign UI.
- Panel admina meczów/zawodników to osobne prywatne repo (React + Vite, Lovable/Supabase) — trzeba go przepiąć
  na nowy adres API (oraz sprawdzić, gdzie i czy jest hostowany).

## 2. Co wiązało projekt z AWS

| Zależność | Gdzie w kodzie | Zamiennik |
|---|---|---|
| EC2 (gunicorn + `next start` pod systemd, Nginx, certbot) | `.github/workflows/deploy.yml`, stare docs | VPS: kontenery za Caddy (auto-HTTPS) |
| PostgreSQL **lokalnie na EC2** (nie RDS) | `settings.py` `DATABASES` | Postgres 16 w kontenerze na VPS (ten sam silnik — zero zmian w kodzie) |
| S3: media (zdjęcia, karty, logo) + static w produkcji | `settings.py` (`DEFAULT_FILE_STORAGE`, `STATICFILES_STORAGE`, `MEDIA_URL`, `AWS_*`), `next.config.ts` (`remotePatterns`) | dysk lokalny (`FileSystemStorage`, wolumen) + Caddy `file_server` dla `/media` i `/static` |
| Backup `pg_dump` timerem na instancji (+ opcjonalnie S3) | tylko na serwerze | `pg_dump` + archiwum mediów, szyfrowane, kopia poza serwerem |
| Cron `update_fixture_statuses` co 5 min | crontab na EC2 | timer systemd albo pętla w kontenerze |
| Twarde hosty/IP EC2 i DuckDNS | `settings.py` `ALLOWED_HOSTS`, `CORS_*`, `CSRF_TRUSTED_ORIGINS` | zmienne środowiskowe |

SES, CloudFront, Route53, Cognito, Lambda — **nie występują**. Klucze AWS służyły tylko do S3.

**Szacunek pracy:** zmiany w kodzie ~1 dzień (settings z env, storage lokalny, compose produkcyjny, workflow),
konfiguracja VPS i pierwsze wdrożenie ~pół dnia, aktualizacje bezpieczeństwa ~1 dzień (niżej). Razem 2–3 dni robocze.

## 3. Zmiany w kodzie (kolejność)

1. **Bezpieczeństwo przed wszystkim innym.** W 01–02.2026 na EC2 dwukrotnie działał malware (koparka)
   uruchamiany w procesie frontendu — zbieżne w czasie z krytycznymi lukami RCE w Next.js/React Server Components.
   `npm audit --omit=dev` pokazuje dziś 1 krytyczną i 4 wysokie podatności. Do zrobienia:
   - aktualizacja `next` (+ `eslint-config-next`) do bieżącej łatanej wersji, `react`/`react-dom` razem z nią;
   - Django 4.2 → 5.2 LTS (4.2 straciło wsparcie bezpieczeństwa w 04.2026), odświeżenie `requirements.txt`;
   - `drf-yasg` na wersję bez `pkg_resources` (dziś wymaga `setuptools<81`);
   - `google-generativeai` (wycofane) → `google-genai`, albo wyłączenie odpowiedzi AI na start.
2. **Settings z env:** `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`, `DEBUG=False` domyślnie
   w produkcji, `SECRET_KEY` bez wartości zastępczej (brak = błąd startu). Usunąć stare IP z kodu.
3. **Storage lokalny:** `MEDIA_ROOT`/`STATIC_ROOT` na wolumenach, `STORAGES` (API Django 4.2+), usunięcie
   `boto3`/`django-storages`; `next.config.ts` → obrazy z własnej domeny. Logika kasowania starych plików
   w sygnałach działa z każdym storage.
4. **Produkcyjny obraz backendu:** gunicorn zamiast `runserver`, użytkownik bez roota, `collectstatic` w buildzie.
5. **Obraz frontendu:** `next build` w obrazie, `next start` jako użytkownik bez roota, system plików tylko do odczytu.
6. Brakująca migracja `matches` (`Fixture.status` choices) — osobny commit.
7. Stary workflow EC2 (już bez triggera na push) zastąpić nowym (sekcja 4).

## 4. Proponowany kształt wdrożenia

- **docker compose** na VPS: `db` (Postgres 16, wolumen), `backend` (gunicorn), `frontend` (`next start`),
  wszystko słucha tylko na `127.0.0.1`, limity pamięci per kontener. Kontenery izolują frontend lepiej niż
  systemd na hoście (lekcja z incydentów: proces frontendu nie może pisać po dysku ani widzieć katalogu domowego).
- **Caddy** (jeden plik strony): `/api/*`, `/admin/*`, `/sitemap.xml` → backend; `/media/*`, `/static/*` → `file_server`;
  reszta → frontend. Najpierw subdomena tymczasowa, potem `grillekstraklasa.pl` + `www` (DNS u rejestratora domeny).
- **Deploy przez GitHub Actions:** push do `main` → job testów (backend z Postgresem jako service + lint/typy/build) →
  job deploy przez SSH dedykowanym kluczem (osobny użytkownik deploy, bez roota): `git pull`,
  `docker compose up -d --build`, `migrate`, smoke test HTTPS. Sekrety tylko w GitHub Secrets i w `.env` na serwerze.
- **Cron meczowy:** timer systemd co 5 min → `docker compose exec backend python manage.py update_fixture_statuses`.
- **Backup:** codziennie `pg_dump -Fc` + archiwum `media/`, szyfrowane, retencja 14 dni, kopia poza VPS;
  raz na kwartał próba odtworzenia na czystej bazie.

## 5. Backup starej bazy — co wiadomo

- Produkcyjna baza: Postgres na EC2, tygodniowy `pg_dump -Fc` do katalogu na instancji (retencja 4) —
  zginął razem z kontem AWS, kopia w S3 była opcjonalna i nie wiadomo, czy ją włączono.
- Jedyny znany ślad kopii poza AWS: dump ręcznie ściągnięty na laptopa przy incydencie **2026-01-25**
  (`backups/ekstraklasa_2026-01-25.dump` w katalogu repo na starym Macu — `backups/` jest w `.gitignore`).
  Na obecnym komputerze go nie ma. Gdzie szukać: stary Mac (katalog repo, `~/Downloads`), Time Machine,
  dyski zewnętrzne.
- **Co warto odzyskać, jeśli dump się znajdzie** (piłkarzy i tak budujemy od nowa):
  - konta użytkowników (`auth_user` + tokeny) — żeby stali bywalcy nie zakładali kont od zera;
  - komentarze z odpowiedziami AI i polubieniami — treść i „klimat” serwisu, materiał na archiwum;
  - oceny (`ratings_rating`, `matches_fixturerating`) i historia meczów — rankingi wszech czasów, „dramaty”;
  - media zawodników (linki do GIF-ów/tweetów), opisy `summary`.
  Zdjęć i kart z S3 nie odzyskamy (bucket usunięty), chyba że są lokalne kopie.
- Odtwarzanie: najpierw do osobnej bazy testowej; starzy zawodnicy zostają (oznaczeni jako nieaktywni,
  nie kasowani), nowe kadry dochodzą obok. Uwaga na `import_players` — kasuje zawodników spoza plików JSON
  razem z ocenami i komentarzami; przed importem na bazę z historią trzeba to zmienić (flaga `is_active`).
- RODO: odtworzone konta to dane osobowe (e-maile) — polityka prywatności na stronie przed startem.

## 6. Odbudowa bazy piłkarzy (sezon 2026/27)

- `backend/data/*.json` ma kadry 14 klubów z 2025/26 — nieaktualne; listę 18 klubów sezonu 2026/27
  (spadki i awanse) zweryfikować na ekstraklasa.org.
- **Źródła** (bez masowego scrapingu — regulaminy większości serwisów go zabraniają):
  1. ekstraklasa.org i oficjalne strony klubów — kadry pierwszych zespołów (źródło prawdy);
  2. 90minut.pl — kadry, pozycje, transfery (dobre do szybkiej weryfikacji);
  3. Transfermarkt, Flashscore, Sofascore — ręczna weryfikacja narodowości/pozycji, bez automatu;
  4. ewentualnie płatne/limitowane API (np. API-Football ma ligę polską) — tylko po decyzji, gdyby
     potrzebna była automatyzacja składów meczowych.
- **Proces:** kadra klubu → JSON w formacie `import_players` (`name`, `position`, `country`, `club`) →
  przegląd człowieka → import na świeżą bazę → aliasy zawodników (`PlayerAlias`) dla importu składów meczowych.
  Dobrze sprawdza się LLM z przeklejoną stroną kadry jako „formatter”, z ręczną kontrolą wyniku.
- Okno transferowe zimą (luty) i latem — powtarzać aktualizację dwa razy w sezonie; docelowo zamiast kasowania
  oznaczać odchodzących jako nieaktywnych.
- Zdjęć piłkarzy nie kopiować z cudzych serwisów (prawa autorskie); zostać przy kartach generowanych/własnych lub bez zdjęć.

## 7. Pomysły na poprawki strony (rekomendowana kolejność)

1. **Start techniczny** — bezpieczeństwo, VPS, kadry 2026/27, wiosenna runda (rusza po przerwie zimowej) jako termin.
2. **Rytm meczowy** — strony meczów kolejki publikowane automatycznie, link po końcowym gwizdku, ranking
   „MVP / najbardziej zgrillowany” po meczu i po kolejce (fundament już jest w module `matches`).
3. **Navbar:** pola login/hasło → przycisk „Zaloguj” + modal; ocenianie meczów działa bez konta (sesja) — eksponować to.
4. **Strona główna:** na pierwszym ekranie aktualny mecz/dramat zamiast ogólnej listy; licznik „dziś oceniono X”.
5. **Mobile UX** — większość ruchu po meczu jest z telefonu; przegląd na prawdziwym urządzeniu.
6. **SEO długiego ogona:** strony „oceny piłkarzy po meczu X–Y”, „MVP N. kolejki”, sitemap z meczami.

## 8. Decyzje

Przyjęte 2026-12-16 (właściciel):
- Domena `grillekstraklasa.pl` przepadła i jej nie odzyskujemy — strona startuje na subdomenie właściciela
  (adres tylko w konfiguracji: `.env` na serwerze i zmienna repozytorium `SITE_URL`, nie w kodzie).
- Starego dumpa nie szukamy — baza startuje od zera.
- Postgres 16 w kontenerze.

Przyjęte domyślnie (do zmiany przez właściciela):
- Odpowiedzi AI pod komentarzami **wyłączone na start** (`AI_COMMENT_REPLIES_ENABLED=False`); kod przeniesiony
  na `google-genai`, więc włączenie = flaga + klucz `GEMINI_API_KEY` (koszt API i moderacja do decyzji).
- Panel admina: na start **Django admin** (`/admin/`); panel Lovable/Supabase nie jest potrzebny do startu.

Otwarte:
- Adres kontaktowy na stronie (`/contact`) wskazuje skrzynkę w utraconej domenie — podać nowy.
- Polityka prywatności (RODO: konta z e-mailem) przed publicznym startem.

## 9. Stan etapu 1 (kod gotowy na produkcję, 2026-12-16)

- Next 15.5.31 / React 19.1.10 (audit produkcyjny: 0 podatności), Django 5.2 LTS, Python 3.12.
- Konfiguracja z env, media na dysku (wolumen), static przez WhiteNoise, bez AWS.
- Obrazy budowane w CI i publikowane w GHCR; `docker-compose.prod.yml` + `deploy/` (Caddyfile, env, timer,
  instrukcja w `deploy/README.md`). Na serwerze tylko `pull` + `up -d`.
- `import_players` nie kasuje zawodników (`is_active=False`), import idempotentny.
