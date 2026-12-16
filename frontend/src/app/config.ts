// Konfiguracja aplikacji
// Przeglądarka: ścieżki względne (/api/...) — w produkcji reverse proxy kieruje je do Django, w dev rewrites.
export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "";

// Serwer Next.js (SSR, route handlers): adres backendu widziany z kontenera frontendu.
// API_INTERNAL_URL czytany w czasie działania (nie wkompilowany w build), np. http://backend:8000.
export function getServerApiBaseUrl(): string {
  return (
    process.env.API_INTERNAL_URL ||
    process.env.NEXT_PUBLIC_API_URL ||
    "http://localhost:8000"
  ).replace(/\/+$/, "");
}

// Publiczny adres strony (kanoniczne URL-e, Open Graph, sitemap w robots.txt).
// Wkompilowany w build (argument NEXT_PUBLIC_SITE_URL obrazu Dockera).
export const SITE_URL = (process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000").replace(/\/+$/, "");

// Inne stałe używane w wielu miejscach
export const MAX_COMMENT_LENGTH = 2000;
