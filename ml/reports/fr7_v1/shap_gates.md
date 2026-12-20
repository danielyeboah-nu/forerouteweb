# FR-7 v1 four-gate SHAP report (real New England)

- Explained model: `lightgbm`
- All four gates: **PASS**

## gate_1_global

- Passed: `True`
- Dynamic |SHAP| share: 0.9681
- Lookup |SHAP| share (lat/lon; history absent): 0.0319
- freezing_precipitation: passed `True` corr 0.8877 (`cat__precipitation_type_snow`)
- bridge_freeze: passed `True` corr 0.5418 (`num__bridge_freeze_risk`)
- crash_history: passed `True` status `not_in_model` (feature dropped from v1)

## gate_2_border

- Passed: `True`
- Action: `keep_lat_lon`
- Unseen-block degradation flag: `False`
- State-proxy flag: `False`
- Border discontinuity: 0.7424

## gate_3_stability

- Passed: `True`
- Status: `scored`
- Median Spearman: 0.9479

## gate_4_parity

- Passed: `True`
- Reloaded max abs diff: 0.0000
- Column-shuffle max abs diff: 0.0000
- Reason codes deterministic: `True`
- Batch latency (s): 0.0143
