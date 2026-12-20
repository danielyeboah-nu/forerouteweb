# FR-7 v2 New England reports

Lean model-card style metrics from the approved v2 pipeline (snapped negatives, forecast visibility, sharded roads, stratified SHAP).

| File | Contents |
|---|---|
| `benchmark.md` | Calibrated scores + ablations |
| `shap_gates.md` | Four SHAP gates (Gate 1 history corr pending design pick) |
| `before_after.md` | Pre/post v2 slice metrics including `on_road` |
| `dataset_summary.json` | Row counts, weather/road coverage, snap distances |

Gate 1 `prior_year_crash_count` corr ≈ −0.690 fails directionally; Gates 2–4 pass. See `shap_gates.md`.
