import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  trailingSlash: true, // Enforce trailing slashes on all routes
  poweredByHeader: false,
  output: "standalone", // obraz Dockera: serwer z .next/standalone, bez pełnych node_modules

  experimental: {
    // Cache ISR tylko w pamięci: kontener ma system plików tylko do odczytu (zapisywalny jest jedynie tmpfs .next/cache).
    isrFlushToDisk: false,
  },

  images: {
    // Bez optymalizatora obrazów Next.js: media (zdjęcia, karty, loga) serwuje reverse proxy prosto z dysku.
    // Mniej powierzchni ataku (sharp/libvips), brak cache na dysku (kontener ma system plików tylko do odczytu).
    unoptimized: true,
  },

  // Dodajemy obsługę przekierowania żądań API w środowisku deweloperskim
  async rewrites() {
    return process.env.NODE_ENV === 'development' ?
      [
        {
          source: '/api/:path*/',
          destination: 'http://localhost:8000/api/:path*/',
        },
        {
          source: '/api/:path*',
          destination: 'http://localhost:8000/api/:path*/',
        },
        {
          source: '/media/:path*',
          destination: 'http://localhost:8000/media/:path*',
        },
      ] : [];
  },
};

export default nextConfig;
