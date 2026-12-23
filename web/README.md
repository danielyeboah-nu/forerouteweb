# ForeRouteWeb — Next.js frontend

The web UI and API orchestrator for ForeRoute. Calls Mapbox (Directions + Geocoding), OpenWeatherMap, and the MLflow model server (`mlflow models serve`) — no FastAPI in the loop for `/api/routes`. Difficulty ratings use the FR-9 contract via mock fixtures or a live `foreroute-api` proxy.

## Setup

```bash
cp .env.local.example .env.local
# Fill in:
#   NEXT_PUBLIC_MAPBOX_TOKEN
#   OPENWEATHER_API_KEY
#   MLFLOW_SERVE_URL (default: http://localhost:5001/invocations)
# Optional live difficulty:
#   DIFFICULTY_API_URL=http://localhost:8000
# Or mock fixtures:
#   DIFFICULTY_MOCK_ENABLED=true

npm install
npm run dev
# http://localhost:3000
```

The MLflow model server must already be running (`cd ../ml && make serve`). If `MLFLOW_SERVE_URL` is unset or the server is down, the app silently falls back to rule-based scoring only.

## Routes

- `POST /api/routes` — body `{ from, to }` (city names or `fromLngLat`/`toLngLat`). Unknown place names return `location_not_found` (no silent Boston fallback).
- `POST /api/difficulty` — FR-9 difficulty API:
  - `DIFFICULTY_MOCK_ENABLED=true` → deterministic fixtures (`docs/difficulty-mock-fixtures.md`)
  - else `DIFFICULTY_API_URL` → proxies to `${DIFFICULTY_API_URL}/v1/difficulty`
  - else → 404
- `/difficulty-mock` — small QA page for mock fixtures (mock flag only).

## Module boundaries

- `lib/difficulty/` — contract types, display-state mapper, mock fixtures, upstream proxy.
- `components/difficulty/` — reusable `StarRating` UI (renders `DifficultyDisplayState` only).
- `components/routes/` — Drive Stack band, stop strip, legend, load-error panel.
- Do not import `ml/` from UI components.

## File map

```
web/
├── app/
│   ├── layout.tsx
│   ├── page.tsx                  # Drive Stack home (search + example data)
│   ├── difficulty-mock/page.tsx  # QA helper for mock fixtures
│   ├── globals.css               # light/dark tokens
│   └── api/
│       ├── routes/route.ts
│       └── difficulty/route.ts   # mock or DIFFICULTY_API_URL proxy
├── components/
│   ├── difficulty/StarRating.tsx
│   ├── difficulty/WhyThisRating.tsx
│   ├── routes/DriveStackBand.tsx
│   ├── routes/TripWeatherTimeline.tsx
│   ├── routes/CrashyStretches.tsx
│   ├── SearchForm.tsx
│   ├── BrandLogo.tsx
│   └── ThemeBrandLogo.tsx
├── lib/
│   ├── difficulty/               # FR-9 client, mapper, mock, proxy
│   ├── tripWeather/              # timeline stops + Open-Meteo forecast
│   ├── crashyStretches/          # visibility + road/town labels
│   ├── geocode/mockLookup.ts
│   ├── ui/tokens.ts
│   ├── types.ts
│   ├── risk.ts
│   ├── mapbox.ts
│   ├── weather.ts
│   └── mlflow.ts
└── ...
```
