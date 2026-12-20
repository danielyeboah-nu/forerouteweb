# Row-count reconciliation (plan acceptance 4) — FR-6

Data: PR #3 `d54d125` normalized Parquets (row totals unchanged from PR #1 `e841c8c`).
Reproduce: `python -m foreroute_ml.reconcile` and `python -m foreroute_ml.build` from `ml/`.

## Before filters

| State | README claim | validation_report normalized | Parquet normalized | Match |
|---|---:|---:|---:|---|
| ME | 362,452 | 362,452 | 362,452 | yes |
| MA | 771,884 | 771,884 | 771,884 | yes |
| CT | 1,227,614 | 1,227,614 | 1,227,614 | yes |
| VT | 183,115 | 183,115 | 183,115 | yes |
| RI | 148,459 | 148,459 | 148,459 | yes |
| **Total** | **2,693,524** | | **2,693,524** | yes |

## Filter funnel (rows after each step)

| Step | ME | MA | CT | VT | RI | Total |
|---|---:|---:|---:|---:|---:|---:|
| pr1_rows | 362,452 | 771,884 | 1,227,614 | 183,115 | 148,459 | 2,693,524 |
| non_null_timestamp | 362,452 | 771,611 | 1,227,614 | 182,992 | 148,459 | 2,693,128 |
| in_window_2021_2025_local | 168,181 | 661,073 | 512,125 | 40,843 | 148,459 | 1,530,681 |
| non_null_coords | 168,181 | 637,069 | 512,125 | 40,047 | 148,459 | 1,505,881 |
| in_state_bbox | 168,181 | 637,069 | 512,124 | 40,047 | 146,507 | 1,503,928 |
| dedup_exact | 168,181 | 637,069 | 512,124 | 40,046 | 146,506 | 1,503,926 |
| time_known | 168,024 | 636,559 | 511,870 | 39,760 | 146,441 | **1,502,654** |

Animal crashes kept (Q5). Labels after filters: `label_all` = 1,502,654; `label_injury_plus` = 348,432.

## Modeling splits (full build, seed 42)

Model positives (local 2022-04-01..2024-12-31 train years + 2025 test): 1,133,381.
Negatives (3:1, collision-filtered): 3,400,143.
Dataset rows written: 4,533,524.

| Split | ME | MA | CT | VT | RI | Total |
|---|---:|---:|---:|---:|---:|---:|
| train | 290,865 | 1,206,527 | 888,823 | 57,408 | 267,910 | 2,711,533 |
| train_holdout | 75,639 | 228,789 | 241,361 | 21,572 | 41,454 | 608,815 |
| test | 28,756 | 80,315 | 87,446 | 8,105 | 16,240 | 220,862 |
| test_in_block | 111,452 | 428,841 | 326,198 | 21,331 | 104,492 | 992,314 |

Leakage checks: shared spatial blocks between headline train and test = 0; temporal OK.

Machine-readable copy: `audit/reconciliation_summary.json`.
