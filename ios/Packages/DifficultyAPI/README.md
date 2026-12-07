# DifficultyAPI

**Boundary:** HTTP client + generated contract types for `POST /api/difficulty`.

- No local schema fork — types come from `contracts/difficulty/`.
- No scoring, star-mapping, or crash-index logic.
- `mapDifficultyToDisplayState` turns API `reason` / transport failures into UI display state (`4xx` stays a contract error).
- Point `DifficultyAPIClient.baseURL` at the mock (`http://localhost:3000` on a Mac, or a tunnel URL — open decision).
