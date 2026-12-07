# Mock `POST /api/difficulty` fixtures (RM-6)

Run the Next.js app locally, then call the mock:

```bash
cd web && npm ci && npm run dev
# http://localhost:3000

curl -s -X POST http://localhost:3000/api/difficulty \
  -H 'content-type: application/json' \
  -d '{
    "departure_time":"2026-12-18T10:00:00-05:00",
    "fixture_id":"stars-3.5",
    "segments":[{"polyline":[[-71.06,42.36],[-71.05,42.37]],"distance_m":1200}]
  }'
```

Malformed requests (missing `departure_time`, empty/invalid geometry) return **4xx** with the error schema — not a `reason` code.

| fixture_id | Response |
|---|---|
| `stars-1` … `stars-5` (0.5 steps) | `{ stars, reason: "ok", probability, coverage_fraction: 1, thresholds_version, model_version }` |
| `coverage-0.80` | rated (`reason: ok`, `coverage_fraction: 0.8`) — coverage boundary |
| `coverage-0.79` | `{ stars: null, reason: "out_of_coverage", coverage_fraction: 0.79, … }` — just below threshold |
| `out-of-coverage` | `{ stars: null, reason: "out_of_coverage", coverage_fraction: 0.12, … }` |
| `model-unavailable` | `{ stars: null, reason: "model_unavailable", coverage_fraction: 1, … }` |
| `slow` | mid rating after ~2.5s delay |
| `error` | HTTP 503 |

Coverage threshold (owner): **0.8** of route length must be in coverage to rate.

`thresholds_version` is currently `stars-v1-provisional` (also the mapping version). `model_version` is `mock-1`.

**Mac reachability (open decision):** run `npm run dev` on the Mac and use `http://localhost:3000`, or tunnel a Linux/dev host. No hosted mock URL is linked in this PR.
