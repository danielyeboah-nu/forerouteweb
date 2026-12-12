# web/lib/difficulty

**Boundary:** the only runtime scoring / star-mapping module for the product.

Both `/api/routes` (later) and `POST /api/difficulty` call into this package. It assembles features, calls the model, maps probability → stars (9 half-star levels), and returns coverage / fallback `reason` values.

This merge ships a **skeleton** only — no live scoring yet. The mock API under `web/app/api/difficulty` returns fixtures so iOS can proceed against the frozen contract.
