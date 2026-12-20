# ml

**Boundary:** training, calibration, data prep, and star-threshold artifacts. This package does **not** serve HTTP and must not be imported from web UI code.

Runtime scoring for the product lives in `web/lib/difficulty/` (skeleton in this merge; full scoring in FR-10/FR-11). The MLflow model server is a separate deployable built from `Dockerfile.model`.

## Layout

```
ml/
├── foreroute_ml/                  # NE dataset, weather, roads, FR-7 training, FR-8 monitor
│   └── monitor/                   # PSI drift, retrain trigger, Evidently reports
├── tests/                         # pytest suite for foreroute_ml
├── CONTRACT.md                    # ML contract draft
├── DATASET_CARD.md                # filter log, labels, splits, enrichment sources
├── reports/fr7_v1/                # shipped FR-7 v1 NE metrics + Q26 stars
├── reports/fr7_v2/                # intermediate with-history NE metrics
├── audit/                         # reconciliation summaries (JSON/Markdown)
├── generated/                     # gitignored build outputs (Parquet)
├── data/                          # training + lookup artifacts
│   ├── boston_*.json / *.csv      # Boston lookups used by the web image
│   └── new_england/               # statewide crash Parquets (Git LFS); not copied into images
├── regenerate_evidently_reports.py
├── download_new_england_crashes.py
├── validate_new_england_crashes.py
├── new_england_sources.py
├── train.py
├── requirements.txt
└── Makefile
```

## Commands

```bash
make install     # pip install -r requirements.txt
make test-ml     # pytest foreroute_ml + new_england_sources
make ne-dataset-sample   # fast FR-6 build (--sample)
make ne-dataset          # full FR-6 build (writes ml/generated/full/)
make ne-train-sample     # FR-7 train/calibrate/SHAP on the synthetic fixture
make ne-monitor-sample   # FR-8 PSI + Evidently on the synthetic fixture
make train       # Boston-era train + log + register best model
make mlflow-ui   # MLflow UI on http://localhost:5000
make serve       # mlflow models serve on http://localhost:5001
make smoke       # curl /invocations with a sample payload
```

One-command dataset build (from `ml/`, after `git lfs pull --include="ml/data/new_england/**"`):

```bash
python -m foreroute_ml.build --sample
python -m foreroute_ml.build --weather-source open-meteo --road-source osm --road-index ml/generated/roads/ne_roads.parquet
```

FR-7 training. `--sample` uses a deterministic fixture and writes reports under `ml/generated/fr7_sample/` (gitignored). Those metrics are not New England crash metrics.

```bash
python -m foreroute_ml.train --sample
```

Full-scale invocation. Prefer per-state Geofabrik extracts and a sharded road index (lower peak memory):

```bash
# Place <state>-latest.osm.pbf files under ml/generated/osm/ (maine, massachusetts, …)
python -m foreroute_ml.roads --pbf-dir ml/generated/osm --out ml/generated/roads/ne
python -m foreroute_ml.build --weather-source open-meteo --road-source osm --road-index ml/generated/roads/ne
python -m foreroute_ml.train --dataset ml/generated/full/ne_training_dataset.parquet --shap-rows 2000
```

A single NE PBF still works (`--download` / `--pbf` → one parquet). Open-Meteo and Geofabrik artifacts stay under `ml/generated/`. `--weather-offline` reads the weather cache only. Visibility comes from the historical-forecast API (capped at 10 km); archive weather omits the null ERA5 visibility field. Negatives snap onto mapped OSM segments within 150 m. A point farther than 25 m from the index is `unknown`, not `arterial`.

Shipped FR-7 v1 New England metrics live under `ml/reports/fr7_v1/` (all four SHAP gates pass; history dropped from the model via `USE_HISTORY_V1 = False`). Intermediate with-history numbers remain in `ml/reports/fr7_v2/`. Q26 star cuts (9 half-star, `higher_stars_safer`): `foreroute_ml/train/stars.py` (SSoT; `calibration.py` re-exports).

## Drift monitoring (FR-8)

```bash
python -m foreroute_ml.monitor --sample
python -m foreroute_ml.monitor --dataset ml/generated/full/ne_training_dataset.parquet --model ml/generated/fr7/model.joblib
```

Retrain when PSI > 0.25 (`PSI_THRESHOLD_DEFAULT`) on any active wire feature or calibrated output probability (reference = training split). Star-bucket monitoring tracks all 9 half-star levels from `foreroute_ml.train.stars`. With `USE_HISTORY_V1 = False`, `prior_year_crash_count` is wire-only for quality reports and does not trip the retrain rule. `regenerate_evidently_reports.py --sample` (or `--dataset` / `--model`) delegates to the same module; omitting those flags keeps the Boston legacy path.

## Feature contract

The served model expects a `dataframe_split` body with the 15 training columns (temperature, precipitation, wind, visibility, humidity, dew point, road type, segment distance, lat/lon, hour, day of week, month, `prior_year_crash_count`). See `MODEL_CARD.md` at the repo root.
