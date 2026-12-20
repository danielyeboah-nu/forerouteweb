# ml

**Boundary:** training, calibration, data prep, and star-threshold artifacts. This package does **not** serve HTTP and must not be imported from web UI code.

Runtime scoring for the product lives in `web/lib/difficulty/` (skeleton in this merge; full scoring in FR-10/FR-11). The MLflow model server is a separate deployable built from `Dockerfile.model`.

## Layout

```
ml/
├── foreroute_ml/                  # NE dataset pipeline (FR-5/FR-6)
├── tests/                         # pytest suite for foreroute_ml
├── CONTRACT.md                    # ML contract draft
├── DATASET_CARD.md                # filter log, labels, splits, enrichment sources
├── audit/                         # reconciliation summaries (JSON/Markdown)
├── generated/                     # gitignored build outputs (Parquet)
├── data/                          # training + lookup artifacts
│   ├── boston_*.json / *.csv      # Boston lookups used by the web image
│   └── new_england/               # statewide crash Parquets (Git LFS); not copied into images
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
make train       # train + log + register best model
make mlflow-ui   # MLflow UI on http://localhost:5000
make serve       # mlflow models serve on http://localhost:5001
make smoke       # curl /invocations with a sample payload
```

One-command dataset build (from `ml/`, after `git lfs pull --include="ml/data/new_england/**"`):

```bash
python -m foreroute_ml.build --sample
python -m foreroute_ml.build
```

## Feature contract

The served model expects a `dataframe_split` body with the 15 training columns (temperature, precipitation, wind, visibility, humidity, dew point, road type, segment distance, lat/lon, hour, day of week, month, `prior_year_crash_count`). See `MODEL_CARD.md` at the repo root.
