"""Generate monitoring_assignment.ipynb for ForeRoute NE (FR-8) + Boston legacy notes."""

from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).resolve().parent / "monitoring_assignment.ipynb"


def md(text: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": text.splitlines(keepends=True)}


def code(text: str) -> dict:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": text.splitlines(keepends=True),
    }


cells: list[dict] = []

cells.append(md("""# ForeRoute — New England Model Monitoring (FR-8)

**Assignment Part 2 / ML-10:** drift monitoring and the PSI retrain trigger for the five covered New England states (ME, MA, CT, VT, RI).

This notebook uses the modular package `foreroute_ml.monitor` against the FR-7 v1 interface:

- 15-column wire input (`prior_year_crash_count` remains on the wire but is **ignored** by v1: `USE_HISTORY_V1 = False`)
- Calibrated LightGBM (`isotonic`), registry name `ForeRoute-NERisk`
- Locked Q26 9 half-star levels (`5.0 … 1.0`, cuts from `foreroute_ml.train.stars`, 5.0★ safest → 1.0★ highest risk)
- Retrain when **PSI > 0.25** (`PSI_THRESHOLD_DEFAULT`) on any *active* input feature or the calibrated output probability (reference = training split)

**Reports produced**
- `reports/01_data_drift.html` (active features)
- `reports/02_data_quality.html` (all 15 wire columns)
- `reports/03_output_drift.html`
- `reports/04_classification_performance.html`
- `retrain_trigger.json` / `retrain_trigger.md`
"""))

cells.append(md("""## 1. Setup

```bash
pip install -r requirements.txt
```

Fast offline path (synthetic fixture + fitted sample model):

```bash
python -m foreroute_ml.monitor --sample --out generated/fr8_sample
```
"""))

cells.append(code("""from __future__ import annotations

import warnings
from pathlib import Path

warnings.filterwarnings("ignore")

from foreroute_ml.monitor import (
    ACTIVE_WIRE_FEATURES,
    WIRE_IGNORED_V1,
    evaluate_retrain_trigger,
    run_ne_monitoring,
)
from foreroute_ml.monitor.config import PSI_THRESHOLD_DEFAULT
from foreroute_ml.schema import WIRE_FEATURES
from foreroute_ml.train.features import USE_HISTORY_V1
from foreroute_ml.train.stars import V1_STAR_CUTS, V1_STAR_LEVELS

PROJECT = Path.cwd()
REPORTS_DIR = PROJECT / "generated" / "fr8_notebook"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

print("USE_HISTORY_V1 =", USE_HISTORY_V1)
print("active features:", len(ACTIVE_WIRE_FEATURES), ACTIVE_WIRE_FEATURES)
print("wire-ignored:", WIRE_IGNORED_V1)
print("Q26 levels:", V1_STAR_LEVELS)
print("Q26 cuts:", V1_STAR_CUTS)
print("PSI threshold:", PSI_THRESHOLD_DEFAULT)
print("wire columns:", len(WIRE_FEATURES))
"""))

cells.append(md("""## 2. Sample monitoring run

`--sample` builds the deterministic synthetic NE fixture, fits a small calibrated LightGBM matching the v1 feature flags, scores the training split as **reference** and the test split as **current**, then writes Evidently HTML plus the retrain-trigger artifacts.
"""))

cells.append(code("""result = run_ne_monitoring(
    sample=True,
    out_dir=REPORTS_DIR,
    psi_threshold=PSI_THRESHOLD_DEFAULT,
    seed=42,
)
decision = result["decision"]
print("trigger:", decision.trigger)
print("breached:", decision.breached)
print("output PSI:", round(decision.output_psi, 4))
print("star TV:", decision.star_bucket_shift.get("total_variation"))
for path in sorted(REPORTS_DIR.glob("*")):
    print("wrote", path.name)
"""))

cells.append(md("""## 3. Inspect the retrain decision

Active-feature PSI drives the trigger. `prior_year_crash_count` appears only in the wire-quality summary while `USE_HISTORY_V1` is false.
"""))

cells.append(code("""import json

payload = json.loads((REPORTS_DIR / "retrain_trigger.json").read_text())
print("active features counted:", len(payload["active_features"]))
print("ignored:", payload["wire_ignored_features"])
print("overall PSI (top 5):")
for name, value in sorted(payload["overall_psi"].items(), key=lambda kv: -kv[1])[:5]:
    print(f"  {name}: {value:.4f}")
print("per-state triggers:")
for state, block in payload["per_state"].items():
    print(f"  {state}: trigger={block.get('trigger')} max_psi={block.get('max_psi')}")
"""))

cells.append(md("""## 4. Full New England run

After FR-6/FR-7 artifacts exist:

```bash
python -m foreroute_ml.monitor \\
  --dataset generated/full/ne_training_dataset.parquet \\
  --model generated/fr7/model.joblib \\
  --out generated/fr8
```

Or via the backward-compatible entrypoint:

```bash
python regenerate_evidently_reports.py --sample
python regenerate_evidently_reports.py --dataset … --model …
# Boston legacy (unchanged default when no NE flags):
python regenerate_evidently_reports.py
```
"""))

cells.append(md("""## 5. Operational policy

Nightly / weekly production job:

1. Read the last production window of scored segment payloads (or the held-out `test` split as a proxy).
2. Compare against the fixed **training** reference (`split == train`).
3. Compute PSI for every **active** wire feature and `prediction_proba`, overall and per state (ME, MA, CT, VT, RI).
4. Emit `retrain_trigger.json` / `.md` and the four Evidently HTML reports.
5. **Retrain** when any active-feature or output PSI exceeds `PSI_THRESHOLD_DEFAULT` (0.25). Wire-only ignored columns are reported for data quality but do not trip the rule.
6. Review Q26 9 half-star bucket share shift alongside PSI (informational; not itself the trigger).
"""))

notebook = {
    "cells": cells,
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.10"},
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}

OUT.write_text(json.dumps(notebook, indent=1))
print(f"wrote {OUT} ({OUT.stat().st_size} bytes, {len(cells)} cells)")
