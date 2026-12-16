# Frontend — Next.js

Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS 4, HeroIcons. Node 20+ (lokalnie działa 22).

## Komendy (z katalogu `frontend/`)

```bash
npm ci                    # instalacja z lockfile
npm run lint              # ESLint (next lint); ostrzeżenia <img> są znane
npm run type-check        # tsc --noEmit
npm run build             # build produkcyjny (lint wyłączony w buildzie — odpal osobno)
./test-build.sh           # lint + typy + czysty build, jak przed deployem
npm run dev -- -p 3100    # dev; /api/* przepisywane na http://localhost:8000 (backend musi działać)
```

Testów jednostkowych frontendu nie ma — weryfikacja to lint + typy + build, a zmiany UI sprawdzaj w przeglądarce.

## Struktura `src/`

- `app/` — strony: `/` (dramaty tygodnia, live najniższe oceny, top), `players/` + `players/[slug]`, `clubs/`,
  `mecze/` + `mecze/[slug]` (ocenianie składu meczu), `about/`, `contact/`.
- `app/components/` — komponenty (podkatalogi: `player/`, `players/`, `comments/`, `form/`, `common/`).
- `app/services/` — wywołania API (`players-service.ts`, `matches-service.ts`); `app/hooks/` — `useAuth`, `useApi` itd.
- `app/types/` — typy odpowiedzi API; `app/config.ts` — `API_BASE_URL` (przeglądarka, domyślnie względne `/api`),
  `getServerApiBaseUrl()` (SSR/route handlers: `API_INTERNAL_URL` w czasie działania), `SITE_URL` (kanoniczne URL-e).
- `app/robots.ts` — robots.txt z `SITE_URL`.
- `app/api/*` — route handlers (proxy do Django dla kilku sekcji strony głównej).
- `middleware.ts` — przekierowanie starych URL-i `/players/<id>` na slug.
- `app/examples/` — martwy przykład refaktoru, nie importować.

## Konwencje

- Komponenty funkcyjne + hooki, typy w `app/types/`, wywołania API przez `services/` lub hooki, nie inline w JSX.
- Adresy API zawsze ze slashem na końcu (`/api/players/`) — backend ma `APPEND_SLASH = False`.
- `trailingSlash: true` w `next.config.ts` — linki wewnętrzne też kończ `/`.
- Teksty w UI po polsku.

## Pułapki

- Auth: token DRF trzymany w `localStorage` (`useAuth`), wysyłany jako `Authorization: Token ...`.
- W dev route handlers z `app/api/*` mają pierwszeństwo przed rewrites; w produkcji reverse proxy kieruje `/api/*`
  do Django, więc te same ścieżki obsługuje backend (`core/urls.py`). Zmieniając jedną stronę, sprawdź drugą.
- Serwerowe `fetch` do API tylko przez `getServerApiBaseUrl()` — `NEXT_PUBLIC_*` są wkompilowane w build z CI.
- Obraz Dockera: `output: "standalone"`, system plików tylko do odczytu (zapis tylko tmpfs `.next/cache`),
  `isrFlushToDisk: false`, optymalizator obrazów wyłączony (`images.unoptimized`).
- Next 15.5 pinuje podatne `postcss`/`sharp` — wymuszone łatane wersje przez `overrides` w `package.json`;
  przy podbijaniu `next` sprawdź, czy override nadal potrzebny (`npm audit --omit=dev`).
- Port 3000 bywa zajęty lokalnie — w dev używaj `-p 3100`.
