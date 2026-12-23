# contracts/difficulty

**Boundary:** single source of truth for `POST /api/difficulty` request and response shapes (FR-9), aligned with the ML contract (§3, §7, §8, §10).

- Authoritative JSON Schema lives in `schema/` (`request`, `response`, `error`).
- TypeScript and Swift types are **generated** into `generated/` — do not hand-edit them.
- Example payloads in `examples/` drive contract tests (valid must pass, invalid must fail).
- Web and iOS clients consume generated types; neither owns a forked schema.

```bash
# From repo root — regenerates TS + Swift from the schema (one command).
./contracts/difficulty/generate.sh
```

CI fails if the schema changes without regenerating types (drift check).

## v1 shape (owner decisions locked)

### Request
- `departure_time` (ISO 8601 **with offset**) is **required**. Time basis is departure + optional per-segment `eta`. There is **no "now" mode**.
- `hour_of_day`, `day_of_week` and `month` are derived from `departure_time` (or segment `eta`) converted to **America/New_York** local time, regardless of the offset sent.
- `segments[]`: WGS84 `polyline`, or `start`/`end` plus optional `midpoint`.
- Optional per-segment `eta` (ISO 8601 with offset).
- Optional per-segment client `weather` in ML §3 units (°C, mm/h liquid equivalent, km/h wind, km visibility, % humidity, `precipitation_type` including `freezingRain`).
- Optional `source`: `mapbox` | `mapkit` (metadata only).
- Optional client `road_type`: accepted on the wire but **ignored in v1** (server looks it up).

### Response
- `stars`: one of `{1, 1.5, …, 5}` or `null`.
- **Star direction (locked 2026-12-20):** `higher_stars_safer` — **5★ = safest/easiest → 1★ = riskiest/hardest** (supersedes the Dec 6 `1★ easiest → 5★ hardest` direction). The half-star enum stays `[1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5]`.
- `reason`: `ok` | `out_of_coverage` | `model_unavailable`. **`stars` is null exactly when `reason != ok`.**
- `probability`: route-level risk probability in `[0, 1]` (debug); may be null when the model did not run. Higher probability must never map to a higher star rating.
- `coverage_fraction`: **required on every response** (including `model_unavailable` and `out_of_coverage`).
- **Coverage rule (owner):** a route is rated only when `coverage_fraction >= 0.8`; otherwise `stars: null`, `reason: out_of_coverage`. When `reason=out_of_coverage`, `coverage_fraction` must be **&lt; 0.8**.
- `thresholds_version`: star-threshold artifact version; **also serves as the mapping version** (no separate `mapping_version` field).
- `model_version`.
- **No per-segment stars.**
- Optional `factors` (ok only): 1–2 non-empty strings. Omitted when `reason != ok`.
- Optional `crash_history` (any reason): `CrashHistory` oneOf — `status: "ok"` with stretches metadata, or `status: "unavailable"` with **no** `stretches` key. Keeps `additionalProperties: false` so validators never reject well-formed crash history on partial-coverage / model-unavailable responses.
- Generated Swift types are **public Codable** structs with snake_case `CodingKeys` and schema-matching enum raw values (see `./generate.sh`). Copies land in `swift-roundtrip/Sources/` and `ios/Packages/DifficultyAPI/Sources/DifficultyAPI/`.
- Generated TypeScript keeps ISO datetimes as `string` (`--no-date-times`) and is copied to `web/lib/difficulty/generated.ts` for Next.


### Errors
Invalid geometry or malformed requests are **HTTP 4xx** with the `DifficultyError` schema (`invalid_request` | `invalid_geometry` | `unknown_fixture_id`). The mock may also return `model_error` (e.g. fixture `error` → 503). These codes are **not** response `reason` values.

## Known train/serve skew (fixed in a follow-up)

From ML contract §11 — **not fixed in this PR**:

1. **UTC vs local hour:** live web scoring still sends UTC hour/day/month; the NE contract uses America/New_York local time.
2. **`segment_distance_m`:** training uses a constant ~1000 m; today's web sends route length / up to 5 segments.
3. **Precipitation intensity units** differ between training and the current web path (contract now specifies mm/h liquid water equivalent).
4. **Model name drift:** `ForeRoute-SegmentRisk` (train.py default) vs `ForeRoute-BostonRisk` (Dockerfile / web). NE registry name proposed as `ForeRoute-NERisk`.

Also noted in §11 but owned by later FR work: silent arterial road-type fallback, Boston bbox vs coverage polygon, brute-force crash lookup, PR #1 timestamp basis mix.
