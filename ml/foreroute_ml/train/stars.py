"""Canonical NE v1 star thresholds (Q26 locked-in: tiered quantiles 10/30/60/85).

Fit on train_holdout of the shipped isotonic-calibrated LightGBM v1 model.
Higher stars = safer (lower crash probability). Integer stars 5 → 1.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

# Ascending probability cuts. 5★ safest … 1★ highest risk.
V1_STAR_CUTS = (0.0705, 0.1354, 0.2685, 0.4530)
V1_STAR_LEVELS = (5, 4, 3, 2, 1)
V1_STAR_METHOD = "tiered_quantiles_10_30_60_85"
V1_THRESHOLDS_VERSION = "2027-01-15.ne-v1"
V1_MODEL_NAME = "ForeRoute-NERisk"
V1_MODEL_VERSION = "1"

# Holdout fit diagnostics (reported on unseen-block test).
V1_TEST_STAR_SHARES = {
    "5": 0.0922,
    "4": 0.2079,
    "3": 0.2915,
    "2": 0.2475,
    "1": 0.1610,
}
V1_TEST_STAR_CRASH_RATES = {
    "5": 0.0436,
    "4": 0.0987,
    "3": 0.2000,
    "2": 0.3578,
    "1": 0.4888,
}


def stars_for_probability(p, cuts=V1_STAR_CUTS) -> int:
    """Map a calibrated probability to an integer star (5 safest → 1 riskiest).

    A probability equal to a cut takes the lower (riskier) band.
    """
    p = float(p)
    if not np.isfinite(p):
        raise ValueError("probability must be finite")
    idx = int(np.searchsorted(np.asarray(cuts, dtype=float), p, side="right"))
    return int(V1_STAR_LEVELS[idx])


def stars_for_many(probs, cuts=V1_STAR_CUTS) -> np.ndarray:
    return np.asarray([stars_for_probability(p, cuts=cuts) for p in np.asarray(probs, dtype=float)], dtype=int)


def v1_star_thresholds_artifact() -> dict:
    return {
        "schema_version": 2,
        "thresholds_version": V1_THRESHOLDS_VERSION,
        "model_name": V1_MODEL_NAME,
        "model_version": V1_MODEL_VERSION,
        "method": V1_STAR_METHOD,
        "aggregator": "max",
        "levels": list(V1_STAR_LEVELS),
        "cuts": list(V1_STAR_CUTS),
        "orientation": "higher_stars_safer",
        "provisional": False,
        "fit": {
            "split": "train_holdout",
            "calibrator": "isotonic",
            "model_family": "lightgbm",
            "quantiles": [0.10, 0.30, 0.60, 0.85],
        },
        "test_diagnostics": {
            "star_shares": V1_TEST_STAR_SHARES,
            "empirical_crash_rates": V1_TEST_STAR_CRASH_RATES,
        },
    }


def write_v1_star_thresholds(path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(v1_star_thresholds_artifact(), indent=2) + "\n")
    return path
