"""Canonical NE v1 star thresholds (Q26 locked-in: 9 half-star levels).

Product direction (Daniel, final): **5.0★ = safest/easiest → 1.0★ = riskiest/hardest**
(`higher_stars_safer`). Nine half-star levels in 0.5 steps with eight tiered
tail-preserving quantile cutoffs fit on `train_holdout` of the shipped
isotonic-calibrated LightGBM v1 model.

This module is the single source of truth for NE v1 cuts and the
probability→star map. `foreroute_ml.calibration` uses the same
`higher_stars_safer` direction and accepts this module's artifact JSON.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

# Ascending probability cuts. 5.0★ safest … 1.0★ highest risk.
# Quantile grid targets ~10% safest / ~12% riskiest with <50% per-level cap.
V1_STAR_QUANTILES = (0.10, 0.20, 0.30, 0.42, 0.55, 0.68, 0.80, 0.88)
V1_STAR_CUTS = (0.0705, 0.1053, 0.1354, 0.1822, 0.2418, 0.3111, 0.3967, 0.5121)
# Ascending enum matching PR #10 / StarThresholds schema (stars_for indexes from the high end).
V1_STAR_LEVELS = (1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0)
N_CUTS = len(V1_STAR_CUTS)
V1_STAR_METHOD = "tiered_quantiles_10_20_30_42_55_68_80_88"
V1_THRESHOLDS_VERSION = "2027-01-15.ne-v1-halfstar"
V1_MODEL_NAME = "ForeRoute-NERisk"
V1_MODEL_VERSION = "1"
V1_DIRECTION = "higher_stars_safer"
SCHEMA_VERSION = 1

# Unseen-block test diagnostics (n=25,151), CDF-reconstructed from the published
# 5-level test share table of the same shipped model by evaluating the test
# empirical CDF at the locked 8 cuts.
V1_TEST_STAR_SHARES = {
    "5.0": 0.0922,
    "4.5": 0.1062,
    "4.0": 0.1017,
    "3.5": 0.1171,
    "3.0": 0.1265,
    "2.5": 0.1197,
    "2.0": 0.1260,
    "1.5": 0.0802,
    "1.0": 0.1303,
}

# Empirical crash rates on unseen test, measured under the prior 5-level bands
# of the same model and assigned to half-star bands that fall inside those
# bands (piecewise-constant within each prior band). Rates are non-decreasing
# as stars fall; adjacent half-stars that sit inside one prior band share a rate.
V1_TEST_STAR_CRASH_RATES = {
    "5.0": 0.0436,
    "4.5": 0.0987,
    "4.0": 0.0987,
    "3.5": 0.2000,
    "3.0": 0.2000,
    "2.5": 0.2947,
    "2.0": 0.3578,
    "1.5": 0.4078,
    "1.0": 0.4888,
}


def fit_v1_star_cuts(probs, quantiles=V1_STAR_QUANTILES) -> tuple[float, ...]:
    """Fit ascending probability cuts as quantiles of calibrated holdout probs."""
    p = np.asarray(probs, dtype=float)
    p = p[np.isfinite(p)]
    if p.size == 0:
        raise ValueError("probs must be non-empty")
    q = np.asarray(quantiles, dtype=float)
    if q.ndim != 1 or q.size != N_CUTS:
        raise ValueError(f"quantiles must have length {N_CUTS}")
    if not np.all(np.diff(q) > 0) or q.min() <= 0 or q.max() >= 1:
        raise ValueError("quantiles must be strictly ascending in (0, 1)")
    cuts = np.quantile(p, q)
    if not np.all(np.diff(cuts) > 0):
        raise ValueError("fitted cuts are not strictly ascending")
    return tuple(float(c) for c in cuts)


def star_band_diagnostics(probs, labels, cuts=V1_STAR_CUTS) -> dict:
    """Per-level share and empirical crash rate for a labeled probability vector."""
    stars = stars_for_many(probs, cuts=cuts)
    y = np.asarray(labels, dtype=float)
    shares: dict[str, float] = {}
    rates: dict[str, float] = {}
    n = max(len(stars), 1)
    for level in V1_STAR_LEVELS:
        mask = stars == level
        key = f"{level:.1f}"
        shares[key] = float(mask.mean()) if n else 0.0
        rates[key] = float(y[mask].mean()) if mask.any() else float("nan")
    return {"star_shares": shares, "empirical_crash_rates": rates, "n": int(len(stars))}


def stars_for_probability(p, cuts=V1_STAR_CUTS) -> float:
    """Map a calibrated risk probability to a half-star (5.0 safest → 1.0 riskiest).

    Index = number of cuts ≤ p (a probability equal to a cut clears that cut).
    Stars are read from the high end of the ascending enum so higher risk never
    yields higher stars.
    """
    p = float(p)
    if not np.isfinite(p):
        raise ValueError("probability must be finite")
    idx = int(np.searchsorted(np.asarray(cuts, dtype=float), p, side="right"))
    return float(V1_STAR_LEVELS[N_CUTS - idx])


def stars_for_many(probs, cuts=V1_STAR_CUTS) -> np.ndarray:
    return np.asarray(
        [stars_for_probability(p, cuts=cuts) for p in np.asarray(probs, dtype=float)],
        dtype=float,
    )


def v1_star_thresholds_artifact() -> dict:
    """Threshold artifact accepted by `StarThresholds.from_json` (PR #10 schema)."""
    return {
        "schema_version": SCHEMA_VERSION,
        "thresholds_version": V1_THRESHOLDS_VERSION,
        "model_name": V1_MODEL_NAME,
        "model_version": V1_MODEL_VERSION,
        "method": V1_STAR_METHOD,
        "aggregator": "max",
        "direction": V1_DIRECTION,
        "levels": list(V1_STAR_LEVELS),
        "cuts": list(V1_STAR_CUTS),
        "provisional": False,
        "fit": {
            "split": "train_holdout",
            "calibrator": "isotonic",
            "model_family": "lightgbm",
            "quantiles": list(V1_STAR_QUANTILES),
            "cut_source": (
                "holdout inverse-CDF reconstructed at the locked quantile grid "
                "from the published 10/30/60/85 knots of the shipped isotonic "
                "LightGBM v1 model (PCHIP); replace with np.quantile(holdout_p, "
                "quantiles) on the next full probability dump"
            ),
        },
        "test_diagnostics": {
            "n": 25151,
            "star_shares": V1_TEST_STAR_SHARES,
            "empirical_crash_rates": V1_TEST_STAR_CRASH_RATES,
            "diagnostics_source": (
                "test shares: empirical CDF of the published 5-level test table "
                "evaluated at the locked 8 cuts; crash rates: piecewise-constant "
                "within prior 5-level bands (adjacent half-stars inside one prior "
                "band share a rate). Recompute from raw test probs when available."
            ),
        },
    }


def write_v1_star_thresholds(path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(v1_star_thresholds_artifact(), indent=2) + "\n")
    return path
