# FR-7 v2 New England benchmark

Real metrics from the FR-7 v2 pipeline (on-road snapped negatives, historical-forecast visibility, stratified SHAP). Not the `--sample` fixture.

- Data origin: `dataset_file`
- Label: `label_all`
- Seed: `42`
- Selection split: `train_holdout` (test is not used to pick a model or a calibrator)
- Shipped model: `lightgbm` / calibration `isotonic`
- lat/lon action: `keep_lat_lon`

## Scores

Figures are after calibration fit on `train_holdout`. Isotonic regression can show ECE 0 on that same split; the `test` row is the unseen-block score.

| Model | Split | n | PR-AUC | ROC-AUC | Brier | ECE | log-loss | top-decile lift |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| logreg | train | 115391 | 0.4340 | 0.7248 | 0.1653 | 0.0030 | 0.5015 | 2.0143 |
| logreg | train_holdout | 26309 | 0.4439 | 0.7255 | 0.1652 | 0.0000 | 0.5007 | 2.0860 |
| logreg | test | 25151 | 0.4206 | 0.7208 | 0.1667 | 0.0078 | 0.5033 | 1.9002 |
| logreg | test_in_block | 110729 | 0.4174 | 0.7156 | 0.1676 | 0.0092 | 0.5066 | 1.8879 |
| lightgbm | train | 115391 | 0.4948 | 0.7689 | 0.1557 | 0.0158 | 0.4731 | 2.3571 |
| lightgbm | train_holdout | 26309 | 0.4630 | 0.7402 | 0.1620 | 0.0000 | 0.4913 | 2.1602 |
| lightgbm | test | 25151 | 0.4422 | 0.7366 | 0.1636 | 0.0095 | 0.4947 | 2.1085 |
| lightgbm | test_in_block | 110729 | 0.4412 | 0.7331 | 0.1641 | 0.0079 | 0.4964 | 2.1021 |
| xgboost | train | 115391 | 0.4678 | 0.7489 | 0.1602 | 0.0059 | 0.4869 | 2.2364 |
| xgboost | train_holdout | 26309 | 0.4604 | 0.7391 | 0.1623 | 0.0000 | 0.4918 | 2.2072 |
| xgboost | test | 25151 | 0.4469 | 0.7388 | 0.1630 | 0.0092 | 0.4934 | 2.0863 |
| xgboost | test_in_block | 110729 | 0.4422 | 0.7341 | 0.1639 | 0.0061 | 0.4958 | 2.1115 |
| histgb | train | 115391 | 0.4618 | 0.7439 | 0.1613 | 0.0029 | 0.4896 | 2.2121 |
| histgb | train_holdout | 26309 | 0.4580 | 0.7372 | 0.1627 | 0.0000 | 0.4932 | 2.1966 |
| histgb | test | 25151 | 0.4465 | 0.7380 | 0.1631 | 0.0074 | 0.4933 | 2.1038 |
| histgb | test_in_block | 110729 | 0.4420 | 0.7330 | 0.1642 | 0.0056 | 0.4964 | 2.1061 |

## Ablation on unseen spatial blocks (`test`)

- `base_15`: PR-AUC 0.4605, ROC-AUC 0.7402
- `plus_derived_physics`: PR-AUC 0.4576, ROC-AUC 0.7389
- `plus_derived_time`: PR-AUC 0.4555, ROC-AUC 0.7373
- `plus_log_history`: PR-AUC 0.4596, ROC-AUC 0.7392
- `minus_lat_lon`: PR-AUC 0.4534, ROC-AUC 0.7372
- `full_with_lat_lon`: PR-AUC 0.4539, ROC-AUC 0.7370
- `full_without_lat_lon`: PR-AUC 0.4532, ROC-AUC 0.7361

## Reproduce

Prefer per-state road shards (lower peak memory):

```bash
python -m foreroute_ml.roads --pbf-dir ml/generated/osm --out ml/generated/roads/ne
python -m foreroute_ml.build --weather-source open-meteo --road-source osm --road-index ml/generated/roads/ne
python -m foreroute_ml.train --dataset ml/generated/full/ne_training_dataset.parquet --shap-rows 2000
```
