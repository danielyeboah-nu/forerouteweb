# ForeRoute ML contract: NE crash-history model → difficulty stars (FR-5 / ML-1)

| | |
|---|---|
| Status | **Draft v0.4, 2026-12-20**. Decisions this version: star direction locked to `higher_stars_safer` (5.0★ safest/easiest → 1.0★ riskiest/hardest), superseding the Dec 6 `1★ easiest → 5★ hardest` direction. Prior: Q5 keep animals in; Q6 all-crash primary with injury+ alongside; Q8 departure time + optional per-segment ETA; coverage ≥ 80% of length with `coverage_fraction`. Q26 locked for NE v1 as 9 half-star levels with tiered quantiles 10/20/30/42/55/68/80/88 (cuts `[0.0705, 0.1053, 0.1354, 0.1822, 0.2418, 0.3111, 0.3967, 0.5121]`). |
| Owner | Abiba (ML). Reviewers: ForeRoute Engineer (FR-9/FR-10), PM |
| Data | `forerouteweb` `main` `e841c8c48c9891cc400239fc4b1ac117b73e7b66` (PR #1), counts reconciled exactly (`audit/reconciliation.md`) |
| Sources | `pm/handoff-ml-contract.md` (ML-1 to ML-10), `pm/merge-plan.md` §3, §5, §8, §9 |
| API contract | `contracts/difficulty/` **does not exist yet** (not on `main` or any remote branch as of 2026-12-06 21:50 EST). This draft follows the request/response shape in merge-plan §3; §10 lists what the FR-9 schema must carry. Re-check alignment when the Engineer's draft lands (target 2026-12-14) |

Words: **segment** is one scoring unit of a submitted route. **Route probability** is the aggregate of segment probabilities. **Stars** are one of {1, 1.5, …, 5} or `null`. Items marked **[open: X]** need a decision from X; **[proposed]** is my recommendation and can be overruled.

---

## 1. Scope and coverage
- Covered states: ME, MA, CT, VT, RI. **NH is not covered**, even though it sits inside any New England bounding box. Everything outside these five states is not covered.
- One whole-route rating. No per-segment stars in any response.
- Training runs offline. The API serves a versioned artifact (§5), and no training happens in a Docker build.

## 2. Training-set spec

### 2.1 Source and window
- Input: `ml/data/new_england/normalized/{me,ma,ct,vt,ri}_crashes.parquet`, plus named raw fields for timestamps, severity and animal class (`foreroute_ml/states.py`).
- Window: local calendar dates **2021-01-01 to 2025-12-31** (the only span all five states cover). 2026 rows are used only for a forward check.
- Crash history for features may reach back before a sample's date (§3.4). MA and RI begin on 2021-01-01, so a sample before 2022 would see a truncated 365-day history. **Training samples therefore start once a full history window exists** (2022-01-01, or 2022-04-01 with the proposed 90-day lag in §3.4). 2021 crashes are used only as feature history. **[proposed]**

### 2.2 Filters, logged with row counts (dataset card; plan acceptance 4)
Applied in this order. Counts are crash rows from `audit/reconciliation.md`.

| Step | Rule | Rows after (total) |
|---|---|---:|
| PR #1 rows | as merged | 2,693,524 |
| non_null_timestamp | `crash_ts` not null | 2,693,128 |
| in_window | local date in 2021-2025 (after the §2.3 correction) | 1,530,681 |
| non_null_coords | lat and lon present (MA and VT have nulls) | 1,505,881 |
| in_state_bbox | `in_state_bbox` true (RI has 1,952 false) | 1,503,928 |
| dedup_exact | unique on (crash_id, crash_ts, lat, lon); never on id alone (RI fatal ids repeat) | 1,503,926 |
| time_known | drop rows at exactly 00:00:00 local (date-only records) | 1,502,654 |

Per-state after `time_known`: ME 168,024; MA 636,559; CT 511,870; VT 39,760; RI 146,441. Full log and duplicate handling: `DATASET_CARD.md` and `audit/reconciliation.md`. The bbox test is the PR #1 rectangle. Once the coverage artifact (§7) exists, `in_state_bbox` is replaced by a point-in-state-polygon test and that count gets logged too.

### 2.3 Timestamps (Q7, verified)
- On `e841c8c`, **ME and CT `crash_ts` are true UTC; MA, VT and RI are local time labelled UTC** (evidence in `audit/Q7_timestamps.md`, including a 0 h RI offset on all 148,459 rows).
- A follow-up PR is expected to store every state's `crash_ts` as true UTC and add `crash_ts_local`. Loaders **detect** the basis (the `crash_ts_local` column if present, otherwise the source local-hour or VT `DayNight` probe) and must not double-shift a corrected file (`foreroute_ml/timestamps.py`).
- The build derives `local_ts` (America/New_York) and `utc_ts` (the true instant). On the fall-back hour, ambiguous times are read as standard time; nonexistent spring-forward times shift forward.
- `utc_ts` is used for weather joins, the negative-sampling collision window and the crash-count window. `local_ts` is used for `hour_of_day`, `day_of_week` and `month`.

### 2.4 Label (Q6) **[decided 2026-12-06]**
- Primary label: positive = every police-reported crash that survives §2.2 (all severities, unknown included), **1,502,654** rows. An **injury+** model (KABC, VT `Injury` counted) is trained alongside and reported (**348,432** positives). Both label columns ship in the dataset. See `audit/Q6_label.md`.
- KAB or KA labels are not possible, because VT has no A/B/C split.

### 2.5 Animal crashes (Q5 / FR-2) **[decided 2026-12-06: keep them in]**
- Animal crashes stay in the positives and in the `prior_year_crash_count` index. They also stay in the negative-sampling collision set. Classification uses the first-harmful-event / crash-type field; `animal_class` is kept in the dataset for slices (`audit/Q5_wildlife.md`).
- RI records no animal field, so any RI animal crashes are already in and cannot be identified.
- Maine scope (statewide vs Portland), the other half of Q5 / FR-2, is still open. This contract uses statewide ME.

### 2.6 Boston Vision Zero vs MassDOT (Q17)
- **[proposed]** MassDOT is the only MA source for training and for the index. Boston Vision Zero is not mixed in, because it is a different reporting system (911 dispatch vs police reports), its raw file isn't in the repo (`ml/data/boston_crashes.csv` is a symlink to a local Mac path), and mixing it would double-count Boston.
- Boston VZ appears only in the ML-8 baseline: the current model is re-scored on a Boston-only slice of the NE test set. Counts for reference: MassDOT rows in the Boston model bbox were 16,081 / 18,540 / 19,218 / 18,577 / 18,125 for 2021-2025; Boston VZ positives in `boston_crash_dataset.csv` were 2,885 / 2,475 / 2,651 / 2,597 / 2,572.
- **[open: Daniel]** where the raw Boston file is, if anyone needs to regenerate the old dataset. Nothing in the NE pipeline needs it.

### 2.7 Negative sampling **[proposed: Boston method, generalized]**
- Ratio 3 negatives per positive, per state and year stratum.
- Location: a randomly chosen positive from the same state and split, plus Gaussian jitter σ = 0.0005° in lat and lon (~55 m in lat, ~39 m in lon at 45°N). The point must fall inside the same state polygon.
- Time: uniform over the same split's time range (train or test separately, so negatives never cross the temporal split).
- Rejection: drop the candidate if **any** crash (animal crashes included, and pre-window history included) lies within 150 m **and** ±2 h of it, using `utc_ts`.
- Seeded (seed recorded in the dataset card). The test-set negatives are generated from test positives only.
- Known limitation: negatives share the positives' locations, so the model learns *when* more than *where*. The "where" signal comes from `prior_year_crash_count`. Alternatives (road-network exposure sampling using the road index) go to the 1/15 report only if time allows.

### 2.8 Sampling for weather and road-type budget
- Weather is fetched per ~2.5 km grid cell per date range, so cost scales with distinct cells × years, not rows. The stratified sample (state × year × road class) is sized after a fetch-budget test in the first week of FR-6 and recorded in the dataset card. No row target is fixed here (Q10 terms are still open).

## 3. Features (15, names unchanged; ML-2)
Bulk training and serving must produce identical values for the same input. Units are fixed here. Order is the MLflow signature order.

| # | Name | Type / unit | Training source | Serving source | Notes |
|---|---|---|---|---|---|
| 1 | `temperature` | float, °C | Open-Meteo archive `temperature_2m` | client weather or server fetch | |
| 2 | `precipitation_type` | enum `none`,`rain`,`snow`,`sleet`,`freezingRain` | WMO `weather_code` + amounts → enum (existing `precip_type_from`) | provider code → same enum (§3.2) | |
| 3 | `precipitation_intensity` | float, **mm/h liquid water equivalent, all types** | Open-Meteo `precipitation` (hourly total, water equivalent) | OWM `rain.1h + snow.1h`; WeatherKit `precipitationIntensity` | **Changed** from today (training used snowfall cm×10 for snow, sleet and freezing rain; the web uses the snow amount for snow and sleet and rain for freezing rain) |
| 4 | `wind_speed` | float, km/h | `wind_speed_10m` (kmh) | OWM m/s ×3.6; WeatherKit km/h | |
| 5 | `visibility` | float, km; missing → 10 | `visibility` m/1000 | OWM m/1000; WeatherKit m/1000 | |
| 6 | `humidity` | float, % 0-100 | `relative_humidity_2m` | OWM %; WeatherKit fraction ×100 | |
| 7 | `dew_point` | float, °C | `dew_point_2m` | OWM: Magnus from T and RH (as web today); WeatherKit `temperatureDewPoint` | Parity test (Q9) |
| 8 | `road_type` | enum `highway`,`arterial`,`residential`,`bridge`,`tunnel` | **[open: Engineer/Daniel, Q23]** one road index built from one source | same index, looked up on the server at the segment midpoint | §3.3 |
| 9 | `segment_distance_m` | float, m | **[proposed]** 1000 for every sample (fixed-length segments) | server resamples each route into ~1000 m segments, so the value is 1000 except for the last remainder segment | Training had a constant 1000 while the web sends route length / 5 today (§11) |
| 10 | `lat` | float, WGS84 | sample point | segment midpoint | |
| 11 | `lon` | float, WGS84 | sample point | segment midpoint | |
| 12 | `hour_of_day` | int 0-23, **America/New_York local** | `local_ts` | local time at the segment's time basis (§3.1) | **Changed**: the web uses UTC today |
| 13 | `day_of_week` | int, 0 = Monday … 6 = Sunday, local | `local_ts` | same | pandas convention, as today |
| 14 | `month` | int 1-12, local | `local_ts` | same | |
| 15 | `prior_year_crash_count` | int | §3.4 over the NE crash set, strictly before the sample | crash-count index (FR-10), same definition | Leakage test (acceptance 5) |

`state` is not a model feature in v1 **[proposed]**. Per-state behaviour, if needed, lives in the star mapping (§6). Adding any feature means a contract change before v1.

### 3.1 Time basis (Q8) **[decided 2026-12-06]**
- The model takes one timestamp per segment: **departure time**, plus the per-segment ETA when the client sends one; otherwise departure time for every segment. **`departure_time` is required on the wire** (ISO 8601 with offset). If the user did not pick a time, the client sends the request time. Local time = America/New_York for every covered state.
- The model trained on observed weather but serves on current or forecast weather. That is a known gap, reported as a slice (forecast horizon) once iOS ETAs exist.

### 3.2 Weather schema mapping (Q9 parity test pending)
| Model field | Open-Meteo (training) | OpenWeather (web) | WeatherKit (iOS) |
|---|---|---|---|
| precipitation_type | WMO 71-77/85-86 or snowfall>0 → snow; 66-67 freezingRain; 56-57 sleet; 51-67/80-82 or rain>0 → rain | 6xx → snow (611-613 sleet); 511 freezingRain; 3xx/5xx → rain | snow → snow; sleet → sleet; hail/mixed → **[open: Engineer]**; rain → rain; freezing rain is not a WeatherKit type |
| precipitation_intensity | `precipitation` mm (hour total) | `rain.1h` + `snow.1h` (or 3h/3) | `precipitationIntensity` mm/h |

The parity test samples NE points and hours and compares the three providers field by field before and after the retrain.

### 3.3 Road type (Q23) **[open: Engineer / Daniel if it is a cost call]**
Bulk Tilequery over millions of training rows is not feasible, and serving must see the same taxonomy. Options:
- **A [proposed]:** an OSM-derived road-class index (Geofabrik New England extract), with `highway=*` mapped onto the 5-value taxonomy using the same rules as `_road_class_to_type` (motorway/trunk → highway; primary/secondary → arterial; tertiary/residential/service/… → residential; `bridge=yes` → bridge; `tunnel=yes` → tunnel; pick the highest class within 25 m). The same index serves training and the server lookup, so parity is exact. ODbL attribution applies.
- **B:** Mapbox Tilequery at serving, and for training the same per-point query on the *sampled* rows only (cached). Parity holds only if Tilequery's data doesn't change between the two calls, and storage terms are open (Q10b).
- No silent "arterial" default: an unknown class is its own logged count. The Boston set is 92.5% arterial today, which fits that fallback.

### 3.4 `prior_year_crash_count` definition (ML-3)
- Population: crashes surviving §2.2, all severities (independent of the label), **including animal crashes**.
- **[proposed] Cell-based, for exact parity:** a fixed grid of 0.001° lat × 0.001° lon (~111 m × ~79 m at 45°N). Count = crashes in the 3×3 cells around the query point's cell (~330 m × 240 m) with `utc_ts` in **[t − L − 365 d, t − L)**.
  - `L` is a reporting lag. **[proposed: L = 90 days]** CT has a ~3-month PDO backlog, so at serving the newest months of the snapshot are under-reported; using the same lag in training keeps the feature distribution the same.
  - Training t = the sample time. Serving t = `index_as_of` (the snapshot date the index was built from), so the serving window is [as_of − L − 365 d, as_of − L).
- Alternative: keep today's 100 m haversine radius (BallTree in training, a grid prefilter at serving). It is closer to the current model, but exact parity at radius boundaries depends on floating-point detail. Acceptance 8 asks for exact equality on 1,000 points, which the cell definition guarantees.
- Deliverable to the Engineer: the definition above, a reference Python implementation in `foreroute_ml/` (due 2027-01-15), and the index artifact (§5).

## 4. Splits and holdouts (ML-5)
- **Temporal:** train on samples dated 2022-01-01 (or 2022-04-01 with L) to 2024-12-31; test on 2025. 2026 is a forward check only.
- **Spatial blocks:** 0.05° × 0.05° blocks (~5.5 × 3.9 km), hashed into 5 folds with seed 42, stratified by state. One fold is held out. A block never appears in both train and test. The block is coarser than the 2.5 km weather cell and the 150 m negative jitter, so neither leaks across.
- **Headline evaluation:** 2025 × held-out blocks. Also reported: 2025 × all blocks, and 5-fold spatial CV on the training years.
- Leakage checks (tests): no block id shared between train and test; no test sample's crash-count window reaches into its own event (strictly before t − L); negatives generated inside their own split.
- Fixed seeds everywhere; metrics reproduce from the repo.

## 5. Model artifact and registry (ML-7)
- Format: MLflow pyfunc wrapping the sklearn pipeline (the existing `ProbaWrapper`, which returns the positive-class probability). The input signature is the 15 columns in §3 order with the dtypes above; the output is a float probability in [0, 1].
- **[proposed]** Registry name `ForeRoute-NERisk`, resolving the `ForeRoute-SegmentRisk` (train.py default) vs `ForeRoute-BostonRisk` (Dockerfile, web) drift; the model card records the old names. Aliases are `staging` and `production`, and rollback means moving the alias back.
- **Release bundle** (one version, one directory, Q13 decides where it lives):
  - `model/` (MLflow)
  - `star_thresholds.json` (§6)
  - `coverage_v{n}.geojson` (§7)
  - `crash_index_v{n}.parquet`, with columns `cell_lat_i`, `cell_lon_i`, `count`, built for `index_as_of`
  - `feature_schema.json` (§3, machine-readable)
  - `model_card.md`
  - `manifest.json`, holding `release_version`, `model_version`, `thresholds_version`, `index_as_of`, data commit and SHA-256 for every file
- The serving container loads the bundle by version; `Dockerfile.model` stops training at build.

## 6. `star_thresholds.json` (ML-6; method = Q26 **[locked: Daniel]**)
`foreroute_ml/train/stars.py` is the single source of truth for NE v1 cuts and the probability→star map. `foreroute_ml/calibration.py` (`StarThresholds`) uses the same PR #10 schema (`direction`, `schema_version: 1`, ascending levels) and accepts the v1 artifact JSON (unknown metadata such as `test_diagnostics` is ignored on load).

**Locked-in v1 (9 half-star levels; tiered quantiles 10/20/30/42/55/68/80/88), fit on `train_holdout` of isotonic LightGBM:**

```json
{
  "schema_version": 1,
  "thresholds_version": "2027-01-15.ne-v1-halfstar",
  "model_name": "ForeRoute-NERisk",
  "model_version": "1",
  "method": "tiered_quantiles_10_20_30_42_55_68_80_88",
  "aggregator": "max",
  "direction": "higher_stars_safer",
  "levels": [1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5],
  "cuts": [0.0705, 0.1053, 0.1354, 0.1822, 0.2418, 0.3111, 0.3967, 0.5121],
  "provisional": false
}
```

**Direction (locked 2026-12-20):** `higher_stars_safer` — **5.0★ = safest/easiest → 1.0★ = riskiest/hardest**. This supersedes the Dec 6 `1★ easiest → 5★ hardest` direction. The half-star enum stays `[1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5]`.

| Stars | Probability band | Meaning |
|---|---|---|
| 5.0★ | `p < 0.0705` | safest / easiest |
| 4.5★ | `0.0705 ≤ p < 0.1053` | |
| 4.0★ | `0.1053 ≤ p < 0.1354` | |
| 3.5★ | `0.1354 ≤ p < 0.1822` | |
| 3.0★ | `0.1822 ≤ p < 0.2418` | |
| 2.5★ | `0.2418 ≤ p < 0.3111` | |
| 2.0★ | `0.3111 ≤ p < 0.3967` | |
| 1.5★ | `0.3967 ≤ p < 0.5121` | |
| 1.0★ | `p ≥ 0.5121` | riskiest / hardest |

A probability equal to a cut takes the lower (riskier) band. Tail-preserving design: ~10% of holdout mass in 5.0★ and ~10–15% in 1.0★, with a <50% per-level cap. See `ml/reports/fr7_v1/q26_calibration.md` for holdout/test diagnostics and rejected alternatives.

Rules (identical in Python and in `web/lib/difficulty/` once wired):
1. Route probability = `aggregator` over segment probabilities: `max` (today's web behaviour), `mean`, or `length_weighted_mean`. Aggregator choice remains pluggable for route scoring.
2. Level index = number of cuts ≤ p (a probability equal to a cut clears that cut); stars = `levels[len(levels) - 1 - index]` so higher risk never yields higher stars. Equivalent helper: `stars_for_probability(p)` from `train/stars.py`.
3. `cuts`: exactly 8, strictly ascending, within [0, 1]. Invalid files are rejected at load and the API returns `model_unavailable`.
4. `state_cuts` remains available only for experimental `per_state_quantile` runs; not used in v1. Each state has 8 cuts, and `cross_state_rule = "segment_state"` means each segment is scored on its own state's scale and the route takes the **min** of the segment stars (riskiest under `higher_stars_safer`; defined for `aggregator = max` only).
5. `direction` must be `higher_stars_safer`.

Checks: stars are **non-increasing** as risk probability rises across all 9 levels (unit-tested); no half-star level above 50% of reference routes.

## 7. Coverage artifact (ML-9)
- `coverage_v{n}.geojson`: a MultiPolygon of ME, MA, CT, VT and RI land boundaries (US Census TIGER/Line cartographic state boundaries, **[proposed]** 1:500k, buffered 200 m outward at the coast and international border, never into NH or NY). It also carries a per-feature `state` property for per-state cuts.
- Point rule: a segment is in coverage if its midpoint is inside the MultiPolygon.
- Route rule **[decided 2026-12-06]:** rate the route from its in-coverage segments if they make up **≥ 80% of route length**; otherwise `stars` is `null` with `reason: out_of_coverage`. The response always includes `coverage_fraction` (in-coverage length / total length). A Boston → Portland ME trip that crosses ~16 mi of NH on I-95 can still be rated if the in-coverage share is at least 80%. Implemented in `foreroute_ml/coverage.py`.
- Tests: NH points (e.g. Concord), border points on both sides, points outside NE, a Boston → Portland route; all included in the 200 fixtures.

## 8. Null reasons
`stars` is `null` exactly when `reason ≠ ok`. Reason codes:
| reason | When | Owner |
|---|---|---|
| `ok` | stars present | |
| `out_of_coverage` | the §7 route rule fails (NH, outside NE) | ML defines, API applies |
| `model_unavailable` | model call failed or timed out, or the artifact or thresholds failed to load or validate | API |
Both non-ok reasons render as "Not enough data". **[open: Engineer]** whether invalid geometry is a 4xx error (my preference) or a third reason; ML doesn't need it.

## 9. Metrics and acceptance (ML-8)
- Pooled and per state, on 2025 × held-out blocks: ROC-AUC, accuracy, precision, recall, F1 at 0.5, Brier score and a reliability curve, and star-level shares.
- Baseline: the current `ForeRoute-BostonRisk` re-scored on the same NE test set and on the Boston-only slice. The quoted 0.6506 is a random-split number and not comparable.
- Targets from the plan: pooled AUC ≥ current model and ≥ 0.65 **[proposed]**; no state < 0.60 **[proposed]**; monotonic stars; 11% ± 5 points per level pooled **[proposed]**.
- Every metric is reported for both labels (§2.4). `animal_class` is available for an optional sensitivity slice; official numbers include animal crashes.
- Drift (ML-10 / FR-8): Evidently reports regenerate on NE via `foreroute_ml.monitor` (overall + per-state ME/MA/CT/VT/RI). **Retrain trigger:** PSI > 0.25 (`foreroute_ml.monitor.config.PSI_THRESHOLD_DEFAULT`) on any *active* wire feature or the calibrated output probability, reference = training split. With `USE_HISTORY_V1 = False`, `prior_year_crash_count` stays on the 15-column wire for data-quality summaries but is excluded from the retrain PSI rule. Q26 star-bucket share shift tracks all 9 half-star levels from `train/stars.py`. CLI: `python -m foreroute_ml.monitor --sample` (or `--dataset` / `--model`).

## 10. What the Engineer's API consumes and must carry (FR-9 alignment)
From ML, at load time: the release bundle (§5).

Request fields ML needs, matching the merge-plan §3 shape:
- `segments[]`: WGS84 polyline, or start/end plus midpoint. The server resamples to ~1000 m segments (§3, feature 9).
- `departure_time` (required, ISO 8601 with offset). If the user did not pick a time, the client sends the request time. Optional per-segment `eta`.
- Optional client weather per segment in the §3 units. When it is absent, the server fetches weather; the server fills or overrides missing fields.
- Optional `source` (`mapbox` or `mapkit`, metadata only). The client road type is ignored in v1; the server looks it up (§3.3).

Server-side steps, all in `web/lib/difficulty/`:
1. Coverage check (§7).
2. Feature assembly (§3), including the road index and crash index lookups.
3. One batched model call.
4. Aggregate the segment probabilities.
5. Apply the cuts (§6).

Response fields ML defines: `stars` (one of 9 levels, or `null`), `reason` (§8), `probability` (route-level, debug), `thresholds_version`, `model_version`, and `coverage_fraction` (§7). **No per-segment stars.**

## 11. Mismatches found in current code (for the Engineer; not fixed by ML)
1. **Time features:** `route.ts` sends `getUTCHours()`, `getUTCDay()` and `getUTCMonth()`, while the Boston training set's `hour_of_day` looks like local time (peak 17, quietest 4). Live scoring is 4-5 h off today. The NE contract uses local time (§3).
2. **`segment_distance_m`:** a constant 1000 in training; route length / up to 5 segments at inference.
3. **Precipitation intensity units** differ between training and the web (§3, feature 3).
4. **`road_type`** is 92.5% "arterial" in training (82,323 of 89,040 rows), which fits the silent fallback; the web falls back too.
5. **Model name drift:** `ForeRoute-SegmentRisk` (train.py default), `ForeRoute-BostonRisk` (Dockerfile, web).
6. **`inTrainingRegion`** is the Boston bbox and must become the §7 coverage test.
7. **The crash lookup** is a brute-force scan of `boston_recent_crashes.json` and will be replaced by the FR-10 index (§3.4).
8. **PR #1 timestamps** are mixed UTC/local (`audit/Q7_timestamps.md`). The ML pipeline detects and corrects them. A follow-up PR is expected to store true UTC plus `crash_ts_local`; loaders must work on both snapshots.

## 12. Open points
**Need the Engineer:**
- E1. Freeze the FR-9 schema in `contracts/difficulty/` with the §10 fields (`departure_time`, `eta`, `coverage_fraction`, `thresholds_version`, `model_version`).
- E2. Server-side resampling to ~1000 m segments (§3, feature 9): agree, or propose another fixed length (the model retrains to match).
- E3. Road-type source (§3.3, Q23): OSM index (A) vs Tilequery (B).
- E4. Crash index definition (§3.4): cell 3×3 with L = 90 d, and who refreshes it how often (Q18).
- E5. WeatherKit hail/mixed mapping, and the parity test plan (Q9).
- E6. Invalid geometry: 4xx vs reason code (§8).
- E7. Where the release bundle lives (Q13, with Daniel).

**Need Daniel:**
- D1. Q26 threshold method (§6): locked for NE v1 as 9 half-star levels with tiered quantiles 10/20/30/42/55/68/80/88 (`higher_stars_safer`). Aggregator (max vs length-weighted mean) remains pluggable for route scoring.
- D2. ~~Q6~~ decided 2026-12-06: all crashes primary, injury+ alongside.
- D3. Q5 animal crashes decided 2026-12-06 (keep them in). **Still open:** Maine scope, statewide vs Portland.
- D4. ~~Q8~~ decided 2026-12-06: departure time, plus a per-segment ETA when the client sends one.
- D5. ~~Coverage rule~~ decided 2026-12-06: rate when ≥ 80% of length is in coverage; always return `coverage_fraction`.
- D6. Q11 data licensing (blocks release, not training).
- D7. Q17: confirm MassDOT-only for MA and where the raw Boston file is (only needed for the old dataset).
- D8. A follow-up PR is fixing PR #1 timestamps and the wildlife flag; no further decision needed for the ML pipeline, which detects either snapshot.
- D9. Whether to pull the milestones earlier (handoff open question).
