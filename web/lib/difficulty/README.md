# web/lib/difficulty

**Boundary:** the only runtime scoring / star-mapping module for the product.

Both `/api/routes` (later) and `POST /api/difficulty` call into this package. It assembles features, calls the model, and maps risk probability → stars under `higher_stars_safer` (5★ safest/easiest → 1★ riskiest/hardest; 9 half-star levels), returning coverage / fallback `reason` values.

Live feature assembly + model call land later (FR-10/FR-11). Until then `POST /api/difficulty`:

- `DIFFICULTY_MOCK_ENABLED=true` → deterministic fixtures
- else `DIFFICULTY_API_URL` (e.g. `http://localhost:8000`) → proxies to `${url}/v1/difficulty`
- else → 404

The web Drive Stack (FR-13) maps responses through `mapDifficultyToDisplayState` and never rounds star values.
