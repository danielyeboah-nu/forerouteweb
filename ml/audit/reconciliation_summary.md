# NE training dataset reconciliation summary

- PR #3 commit: `d54d125e199e08b141bdce59414c61843e67e65c`
- Sample mode: `False`
- Seed: `42`
- Reporting lag L: 90 d; history: 365 d
- Train sample window (local): 2022-04-01 .. 2024-12-31
- Weather source: none (offline placeholder; Open-Meteo archive planned for FR-6 fetch budget)
- Road-class source: none (offline placeholder; proposed bulk source = OSM Geofabrik New England extract mapped via highway=* → 5-class taxonomy, CONTRACT §3.3 A)

## Parquet vs validation_report (before filters)

| State | validation_normalized_rows | parquet_normalized_rows |
|---|---:|---:|
| ME | 362,452 | 362,452 |
| MA | 771,884 | 771,884 |
| CT | 1,227,614 | 1,227,614 |
| VT | 183,115 | 183,115 |
| RI | 148,459 | 148,459 |
| **Total** | | **2,693,524** |

## Filter funnel (rows after each step)

| Step | ME | MA | CT | VT | RI | Total |
|---|---:|---:|---:|---:|---:|---:|
| pr1_rows | 362,452 | 771,884 | 1,227,614 | 183,115 | 148,459 | 2,693,524 |
| non_null_timestamp | 362,452 | 771,611 | 1,227,614 | 182,992 | 148,459 | 2,693,128 |
| in_window_2021_2025_local | 168,181 | 661,073 | 512,125 | 40,843 | 148,459 | 1,530,681 |
| non_null_coords | 168,181 | 637,069 | 512,125 | 40,047 | 148,459 | 1,505,881 |
| in_state_bbox | 168,181 | 637,069 | 512,124 | 40,047 | 146,507 | 1,503,928 |
| dedup_exact | 168,181 | 637,069 | 512,124 | 40,046 | 146,506 | 1,503,926 |
| time_known | 168,024 | 636,559 | 511,870 | 39,760 | 146,441 | 1,502,654 |

## Labels (positives after filters)

- label_all: 1,502,654
- label_injury_plus: 348,432
- model positives (train/test window): 1,133,381

## Split counts (modeling rows)

| Split | Rows |
|---|---:|
| test | 220,862 |
| test_in_block | 992,314 |
| train | 2,711,533 |
| train_holdout | 608,815 |

- Negatives synthesized: 3,400,143
- Spatial leakage: False (shared blocks=0)
- Temporal OK: True
- Dataset rows written: 4,533,524
- Path: `ml/generated/full/ne_training_dataset.parquet` (gitignored)
