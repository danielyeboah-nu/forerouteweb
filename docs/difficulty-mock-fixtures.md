# Mock `POST /api/difficulty` fixtures

The mock is gated by **`DIFFICULTY_MOCK_ENABLED=true`**. When the flag is off (production default):

- if **`DIFFICULTY_API_URL`** is set (e.g. `http://localhost:8000`), `POST /api/difficulty` proxies to `${DIFFICULTY_API_URL}/v1/difficulty` (trailing slash stripped)
- otherwise `POST /api/difficulty` returns 404

`/difficulty-mock` is only available when the mock flag is on. Staging Cloud Run sets the mock flag to `true`.

```bash
cd web && DIFFICULTY_MOCK_ENABLED=true npm ci && DIFFICULTY_MOCK_ENABLED=true npm run dev
# http://localhost:3000

curl -s -X POST http://localhost:3000/api/difficulty \
  -H 'content-type: application/json' \
  -d '{
    "departure_time":"2026-12-18T10:00:00-05:00",
    "fixture_id":"stars-3.5",
    "segments":[{"polyline":[[-71.06,42.36],[-71.05,42.37]],"distance_m":1200}]
  }'
```

Requests are validated with `request.schema.json` (ajv). Malformed requests (`now` / `tomorrow`, timestamps without offset, `source: google`, unknown fields, string polylines, empty start/end) return **4xx** with the `DifficultyError` schema — not a `reason` code.

Star direction (locked 2026-12-20): **`higher_stars_safer`** — **5★ = safest/easiest → 1★ = riskiest/hardest**. Fixture probabilities follow that map (`stars-5` ≈ `0.05`, `stars-1` ≈ `0.65`).

| fixture_id | Response |
|---|---|
| `stars-1` … `stars-5` (0.5 steps) | `{ stars, reason: "ok", probability, coverage_fraction: 1, thresholds_version, model_version }` (higher stars ↔ lower risk probability) |
| `coverage-0.80` | rated (`reason: ok`, `coverage_fraction: 0.8`) — coverage boundary |
| `coverage-0.79` | `{ stars: null, reason: "out_of_coverage", coverage_fraction: 0.79, … }` — just below threshold |
| `out-of-coverage` | `{ stars: null, reason: "out_of_coverage", coverage_fraction: 0.12, … }` |
| `model-unavailable` | `{ stars: null, reason: "model_unavailable", coverage_fraction: 1, … }` |
| `slow` | mid rating after ~2.5s delay |
| `error` | HTTP 503 `{ error: "model_error", message: … }` |

Coverage threshold (owner): **0.8** of route length must be in coverage to rate.

`thresholds_version` is currently `stars-v1-provisional` (also the mapping version). `model_version` is `mock-1`.

Contract CI also runs `npm run check:mock` under `contracts/difficulty` (starts Next with the flag, hits fixtures, checks determinism, probes bad requests).

**Mac reachability (open decision):** run `npm run dev` on the Mac with the flag set and use `http://localhost:3000`, or tunnel a Linux/dev host. No hosted mock URL is linked in this PR.
