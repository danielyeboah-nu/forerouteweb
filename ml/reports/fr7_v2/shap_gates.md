# FR-7 v2 four-gate SHAP report

Real New England run (stratified SHAP sample, ≥2000 uniform rows). Explained model: `lightgbm`.

## gate_1_global

- Passed: `False`
- Dynamic |SHAP| share: 0.8972
- Lookup |SHAP| share (history + lat/lon): 0.1028
- freezing_precipitation: passed `True` corr 0.9105 (cat__precipitation_type_snow)
- bridge_freeze: passed `True` corr 0.7485 (cat__road_type_bridge)
- crash_history: passed `False` corr -0.6897 (num__prior_year_crash_count)

**Note:** Gate 1 fails on `prior_year_crash_count` direction (corr ≈ −0.690). Design pick pending Daniel — keep, invert, drop, or re-spec the history feature. Gates 2–4 pass.

## gate_2_border

- Passed: `True`
- Action: `keep_lat_lon`
- Unseen-block degradation flag: `False`
- State-proxy flag: `False`
- Border discontinuity: 0.4700

## gate_3_stability

- Passed: `True`
- Status: `scored`
- Median Spearman: 0.9618

## gate_4_parity

- Passed: `True`
- Reloaded max abs diff: 0.0000
- Column-shuffle max abs diff: 0.0000
- Reason codes deterministic: `True`
- Batch latency (s): 0.0108
