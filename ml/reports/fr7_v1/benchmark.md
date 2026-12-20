# FR-7 v1 benchmark (real New England)

- Data origin: real NE training dataset (277,580 rows; ME/MA/CT/VT/RI)
- Label: `label_all`
- Seed: `42`
- Selection split: `train_holdout` (test is not used to pick a model or a calibrator)
- Shipped model: `lightgbm` / calibration `isotonic`
- lat/lon action: `keep_lat_lon`
- History: `prior_year_crash_count` **not in the model** (`USE_HISTORY_V1 = False`); column remains on the 15-feature wire

## Scores

Figures are after calibration fit on `train_holdout`. Headline generalization is the unseen-block `test` row (n=25,151).

| Model | Split | n | PR-AUC | ROC-AUC | Brier | ECE | log-loss | top-decile lift |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| lightgbm | test | 25151 | 0.4376 | 0.7296 | 0.1648 | 0.0093 | 0.4992 | 2.0290 |
| xgboost | test | 25151 | 0.4454 | 0.7334 | 0.1639 | 0.0084 | — | — |
| histgb | test | 25151 | 0.4455 | 0.7331 | 0.1640 | 0.0076 | — | — |
| logreg | test | 25151 | 0.4241 | 0.7182 | 0.1673 | 0.0095 | — | — |
| boston_legacy | test | 25151 | 0.3028 | 0.5983 | 0.1829 | 0.0078 | — | — |

Compact ROC / PR / Brier / ECE on `test`: LightGBM `0.7296 / 0.4376 / 0.1648 / 0.0093`; XGBoost `0.7334 / 0.4454 / 0.1639 / 0.0084`; HistGB `0.7331 / 0.4455 / 0.1640 / 0.0076`; LogReg `0.7182 / 0.4241 / 0.1673 / 0.0095`; legacy Boston `0.5983 / 0.3028 / 0.1829 / 0.0078`.
