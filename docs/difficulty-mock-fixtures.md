# Mock `POST /api/difficulty` fixtures (RM-6)

Run the Next.js app locally, then call the mock:

```bash
cd web && npm ci && npm run dev
# http://localhost:3000

curl -s -X POST http://localhost:3000/api/difficulty \
  -H 'content-type: application/json' \
  -d '{"fixture_id":"stars-3.5","segments":[{"polyline":[[-71.06,42.36],[-71.05,42.37]],"distance_m":1200,"departure":"2026-12-18T15:00:00Z"}]}'
```

| fixture_id | Response |
|---|---|
| `stars-1` … `stars-5` (0.5 steps) | `{ stars: <level>, reason: "ok", mapping_version }` |
| `out-of-coverage` | `{ stars: null, reason: "out_of_coverage", … }` |
| `model-unavailable` | `{ stars: null, reason: "model_unavailable", … }` |
| `slow` | same as mid rating after ~2.5s delay |
| `error` | HTTP 503 JSON error body |

`mapping_version` is currently `stars-v1-provisional`.

**Mac reachability (open decision):** run `npm run dev` on the Mac and use `http://localhost:3000`, or tunnel a Linux/dev host. No hosted mock URL is linked in this PR.
