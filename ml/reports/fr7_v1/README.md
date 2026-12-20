# FR-7 v1 New England reports (shipped)

Final real-NE evaluation after dropping `prior_year_crash_count` from the model (wire column retained). Dataset: 277,580 rows across ME/MA/CT/VT/RI; 6 seasonal 14-day windows 2023–2025; 3:1 corridor negatives snapped to OSM; unseen spatial-block `test` n=25,151.

| File | Contents |
|---|---|
| `benchmark.md` | Calibrated scores (LightGBM + isotonic shipped) |
| `shap_gates.md` | All four SHAP gates PASS |
| `gate1_history_decision.md` | Why history was dropped from v1 |
| `q26_calibration.md` | Locked star thresholds (9 half-star; tiered quantiles 10/20/30/42/55/68/80/88) |
| `before_after.md` | v2 (with history) → v3/v1 (history dropped) vs Boston legacy |

`../fr7_v2/` keeps the intermediate with-history run for comparison.
