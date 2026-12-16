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
- `app/types/` — typy odpowiedzi API; `app/config.ts` — `API_BASE_URL` z `NEXT_PUBLIC_API_URL`.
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
- `next.config.ts` → `images.remotePatterns` wskazuje stary bucket S3 — do zmiany razem z przenosinami mediów.
- `npm audit --omit=dev` pokazuje krytyczne podatności w `next` — aktualizacja przed publicznym startem jest obowiązkowa.
- Port 3000 bywa zajęty lokalnie — w dev używaj `-p 3100`.
