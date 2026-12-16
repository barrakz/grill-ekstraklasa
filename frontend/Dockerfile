# Obraz produkcyjny frontendu: next build w obrazie, serwer Next.js (output standalone) jako użytkownik
# bez roota; pliki aplikacji należą do roota, więc proces nie może ich zmieniać (w compose: read_only).
# NEXT_PUBLIC_SITE_URL jest wkompilowany w build (kanoniczne URL-e) — podawany przez CI jako build-arg.
FROM node:22-alpine AS deps
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund

FROM node:22-alpine AS build
WORKDIR /app
ARG NEXT_PUBLIC_SITE_URL=""
ENV NEXT_PUBLIC_SITE_URL=$NEXT_PUBLIC_SITE_URL \
    NEXT_TELEMETRY_DISABLED=1
COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN npm run build

FROM node:22-alpine AS runtime
WORKDIR /app
ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    PORT=3000 \
    HOSTNAME=0.0.0.0
COPY --from=build /app/.next/standalone ./
COPY --from=build /app/.next/static ./.next/static
COPY --from=build /app/public ./public
# Jedyny zapisywalny katalog (cache ISR/fetch); w compose montowany jako tmpfs.
RUN mkdir -p .next/cache && chown node:node .next/cache
USER node
EXPOSE 3000
CMD ["node", "server.js"]
