# Gate 1 history decision (v1)

## Decision

Drop `prior_year_crash_count` (and `log1p_prior_year_crash_count`) from the **v1 model feature matrix**. Keep the column on the 15-feature wire contract so clients still send it; the serialized pipeline ignores it (`USE_HISTORY_V1 = False`).

## Why

Under corridor-jittered / road-snapped negatives, crash-history SHAP direction inverted in Gate 1:

| Probe | Result |
|---|---|
| v2 0.001° cell-based Pearson (feature vs SHAP) | −0.6897 |
| 0.05° corridor bucket `log1p` Pearson | −0.1351 |
| Raw Spearman | −0.1191 |
| U-shaped SHAP quintiles | +0.0857, −0.0328, −0.0685, −0.0384, +0.0203 |
| Residential univariate test AUC | 0.473 |

Higher recorded history was pushing risk **down** in the explanation, which fails directional sanity for a crash-history feature. Corridor negatives sit on the same roads as positives, so local history no longer separates classes the way a random-location negative design would.

## Consequences

- Gate 1 marks `crash_history` as `not_in_model` and **passes**.
- Gates 2–4 still pass with `keep_lat_lon`.
- Ablation variant `plus_log_history` still turns history back on for quantitative comparison.
