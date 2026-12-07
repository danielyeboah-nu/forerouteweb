# ForeRouteWeb — Next.js frontend

The web UI and API orchestrator for ForeRoute. Calls Mapbox (Directions + Geocoding), OpenWeatherMap, and the MLflow model server (`mlflow models serve`) — no FastAPI in the loop.

## Setup

```bash
cp .env.local.example .env.local
# Fill in:
#   NEXT_PUBLIC_MAPBOX_TOKEN
#   OPENWEATHER_API_KEY
#   MLFLOW_SERVE_URL (default: http://localhost:5001/invocations)

npm install
npm run dev
# http://localhost:3000
```

The MLflow model server must already be running (`cd ../ml && make serve`). If `MLFLOW_SERVE_URL` is unset or the server is down, the app silently falls back to rule-based scoring only.

## Routes

- `POST /api/routes` — body `{ from, to }` (city names or `fromLngLat`/`toLngLat`). Returns ranked-by-risk alternatives with per-segment weather, rule-based risk score, and (when MLflow is reachable) ML hazard probability.
- `POST /api/difficulty` — **mock** difficulty API (requires `DIFFICULTY_MOCK_ENABLED=true`). Deterministic per `fixture_id`. See `docs/difficulty-mock-fixtures.md`. Does not change `/api/routes` behavior.
- `/difficulty-mock` — small QA page for mock fixtures (same env flag).

## Module boundaries

- `lib/difficulty/` — only runtime scoring / star-mapping module (skeleton in this merge).
- `components/difficulty/` — reusable `StarRating` UI (renders `DifficultyDisplayState` only).
- Do not import `ml/` from UI components.

## File map

```
web/
├── app/
│   ├── layout.tsx
│   ├── page.tsx                  # client home (search + map + cards + detail)
│   ├── difficulty-mock/page.tsx  # QA helper for mock fixtures
│   ├── globals.css
│   └── api/
│       ├── routes/route.ts       # orchestrator: Mapbox → Weather → MLflow → score
│       └── difficulty/route.ts   # mock POST /api/difficulty
├── components/
│   ├── difficulty/StarRating.tsx
│   ├── SearchForm.tsx
│   ├── MapView.tsx
│   ├── RouteCard.tsx
│   ├── RouteDetail.tsx
│   └── RiskBadge.tsx
├── lib/
│   ├── difficulty/               # scoring skeleton + mock fixtures
│   ├── types.ts
│   ├── risk.ts
│   ├── mapbox.ts
│   ├── weather.ts
│   └── mlflow.ts
└── ...
```

