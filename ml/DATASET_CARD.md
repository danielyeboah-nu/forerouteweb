# ForeRoute NE training dataset card (FR-6)

| | |
|---|---|
| Status | FR-6 dataset + FR-7 v2 training pipeline (snapped negatives, forecast visibility, sharded roads, stratified SHAP). |
| Source | `forerouteweb` `main` at PR #3 `d54d125` (timestamp UTC fix + wildlife mapping). Counts reconcile to PR #1 `e841c8c` row totals. |
| Reproduce | From `ml/`: `python -m foreroute_ml.build --sample` or full build with `--road-index` pointing at a parquet or shard dir. Requires Git LFS Parquets under `data/new_england/`. |
| Outputs | Written to `ml/generated/` (gitignored). Lean FR-7 v2 metrics under `ml/reports/fr7_v2/`. Audit summaries under `ml/audit/`. |

Decided 2026-12-06: primary label = all crashes; injury-or-worse alongside. Animal crashes stay in. Coverage and time-basis rules are in `CONTRACT.md`.

## Duplicate handling

`crash_id` is not unique in VT or RI. Dedup rule: drop exact repeats of `(crash_id, crash_ts, lat, lon)`, keeping the first row. Never dedupe on `crash_id` alone. Detail: `audit/reconciliation.md`.

## Filter funnel (positives, before sampling)

Window is by local calendar date (`crash_ts_local` / derived `local_ts`). Animal crashes are kept. Counts match the FR-5 audit on this snapshot.

| Step | ME | MA | CT | VT | RI | Total |
|---|---:|---:|---:|---:|---:|---:|
| pr1_rows | 362,452 | 771,884 | 1,227,614 | 183,115 | 148,459 | 2,693,524 |
| non_null_timestamp | 362,452 | 771,611 | 1,227,614 | 182,992 | 148,459 | 2,693,128 |
| in_window_2021_2025_local | 168,181 | 661,073 | 512,125 | 40,843 | 148,459 | 1,530,681 |
| non_null_coords | 168,181 | 637,069 | 512,125 | 40,047 | 148,459 | 1,505,881 |
| in_state_bbox | 168,181 | 637,069 | 512,124 | 40,047 | 146,507 | 1,503,928 |
| dedup_exact | 168,181 | 637,069 | 512,124 | 40,046 | 146,506 | 1,503,926 |
| time_known (drop exact 00:00:00 local) | 168,024 | 636,559 | 511,870 | 39,760 | 146,441 | **1,502,654** |

## Labels (locked)

| Label | ME | MA | CT | VT | RI | Total |
|---|---:|---:|---:|---:|---:|---:|
| All crashes (primary) | 168,024 | 636,559 | 511,870 | 39,760 | 146,441 | 1,502,654 |
| Injury or worse (K, A, B, C, or VT/MA `I`) | 39,691 | 148,847 | 123,252 | 8,745 | 27,897 | 348,432 |

Both columns ship in the built dataset (`label_all`, `label_injury_plus`).

## Training sample window and splits (ML-5)

- Reporting lag `L = 90` days; history window 365 days (`CONTRACT.md` §3.4).
- Modeling positives: local dates **2022-04-01 .. 2024-12-31** (train years) and **2025** (test). 2021 rows are history-only for `prior_year_crash_count`. 2026 is forward-check only (excluded).
- Spatial blocks: 0.05° × 0.05°, hashed into 5 folds with seed 42; fold 0 held out. A geographic block never appears in both headline train and test.
- Headline evaluation: 2025 × held-out blocks. Also retained: `test_in_block` (2025 × non-holdout) and `train_holdout` (train years × holdout).

Full-run modeling row counts (positives + 3:1 negatives):

| Split | Rows |
|---|---:|
| train | 2,711,533 |
| train_holdout | 608,815 |
| test | 220,862 |
| test_in_block | 992,314 |

Negatives synthesized: 3,400,143. Seed: 42.

## Weather and road-class sources

| Feature group | Bulk training source | Offline default |
|---|---|---|
| Weather (7 fields) | Open-Meteo archive (no visibility field) + historical-forecast visibility (capped 10 km), grid-cached (`--weather-source open-meteo`) | `--weather-source stub` leaves columns missing |
| Road class | Shared OSM Geofabrik index (single parquet or per-state shards), 25 m lookup (`--road-source osm --road-index ...`) | `--road-source stub` sets `road_type=unknown` |

`--weather-source stub --road-source stub` is the offline path. `--weather-offline` reads the Open-Meteo Parquet cache and does not call the network. Lookups with no cached hour stay missing. Fog WMO codes 45/48 map to `precipitation_type=none` (visibility carries fog). Negatives are snapped onto mapped OSM segments within 150 m before the collision test. A point more than 25 m from a mapped road is `unknown`.

## FR-7 v1 / v2 metrics

See `ml/reports/fr7_v1/` for the shipped v1 run and `ml/reports/fr7_v2/` for the intermediate with-history run (`benchmark.md`, `shap_gates.md`, `before_after.md`, `dataset_summary.json`).

**Gate 1 history:** On the v2 NE run, `prior_year_crash_count` SHAP direction inverted (corr ≈ −0.690). Daniel's v1 pick: keep the column on the 15-feature wire but **exclude it from the model** (`USE_HISTORY_V1 = False` in `foreroute_ml/train/features.py`). Gate 1 marks `crash_history` as `not_in_model` and passes; Gates 2–4 pass. Detail: `reports/fr7_v1/gate1_history_decision.md`.

## `prior_year_crash_count`

Cell-based 0.001° grid, 3×3 neighborhood, window `[t − L − 365d, t − L)` on `utc_ts`. Remains on the 15-column wire; v1 model ignores it (`USE_HISTORY_V1 = False`). Unit tests assert zero temporal leakage (legal window recount + lag-gap exclusion).

## Drift monitoring (FR-8 / ML-10)

- Package: `foreroute_ml/monitor/` (PSI, per-state slices, Q26 9 half-star bucket shift, Evidently HTML, retrain trigger).
- Covered states: ME, MA, CT, VT, RI.
- Reference = `split == train`; current = holdout/production window (default `test`).
- Active-feature PSI uses the FR-7 v1 active wire set (all 15 columns except `prior_year_crash_count` while `USE_HISTORY_V1 = False`). Data-quality reports still cover the full wire.
- **Retrain rule:** PSI > 0.25 on any active feature or calibrated `prediction_proba` (threshold SSoT: `foreroute_ml.monitor.config.PSI_THRESHOLD_DEFAULT`).
- Star-bucket shares track all 9 half-star levels from `foreroute_ml.train.stars` (`5.0 … 1.0`, `higher_stars_safer`).
- Reproduce: `python -m foreroute_ml.monitor --sample` or `--dataset … --model …`.

## Still deferred (later FR / open Qs)

- History-feature redesign if a later model version re-enables `prior_year_crash_count` (`USE_HISTORY_V1`).
- Q26 star-threshold method. **Locked for NE v1:** 9 half-star levels (`5.0 … 1.0`) with tiered quantiles 10/20/30/42/55/68/80/88 → cuts `[0.0705, 0.1053, 0.1354, 0.1822, 0.2418, 0.3111, 0.3967, 0.5121]` (**5.0★ safest → 1.0★ highest risk**). Canonical export: `foreroute_ml/train/stars.py` (SSoT; `calibration.py` re-exports PR #10 schema with `direction` / `schema_version: 1`). Report: `reports/fr7_v1/q26_calibration.md`.
