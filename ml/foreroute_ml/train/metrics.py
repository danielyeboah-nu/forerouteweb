"""Slice metrics. PR-AUC is the primary score."""
from __future__ import annotations

import numpy as np
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    log_loss,
    roc_auc_score,
)

from ..schema import MODEL_STATES


def expected_calibration_error(y, p, n_bins: int = 10) -> float:
    y = np.asarray(y, dtype=float)
    p = np.asarray(p, dtype=float)
    if len(y) == 0:
        return float("nan")
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    for i in range(n_bins):
        if i == n_bins - 1:
            mask = (p >= edges[i]) & (p <= edges[i + 1])
        else:
            mask = (p >= edges[i]) & (p < edges[i + 1])
        if not np.any(mask):
            continue
        ece += float(mask.mean()) * abs(float(y[mask].mean()) - float(p[mask].mean()))
    return float(ece)


def top_decile_lift(y, p) -> float | None:
    y = np.asarray(y, dtype=float)
    p = np.asarray(p, dtype=float)
    if len(y) == 0 or y.mean() <= 0:
        return None
    k = max(1, int(round(0.1 * len(y))))
    top = np.argpartition(p, -k)[-k:]
    return float(y[top].mean() / y.mean())


def binary_metrics(y, p) -> dict:
    y = np.asarray(y).astype(int)
    p = np.clip(np.asarray(p, dtype=float), 0.0, 1.0)
    out = {
        "n": int(len(y)),
        "positive_rate": float(y.mean()) if len(y) else None,
        "pr_auc": None,
        "roc_auc": None,
        "brier": None,
        "ece": None,
        "log_loss": None,
        "top_decile_lift": None,
    }
    if len(y) == 0:
        return out
    out["brier"] = float(brier_score_loss(y, p))
    out["ece"] = expected_calibration_error(y, p)
    out["top_decile_lift"] = top_decile_lift(y, p)
    if len(np.unique(y)) < 2:
        return out
    out["pr_auc"] = float(average_precision_score(y, p))
    out["roc_auc"] = float(roc_auc_score(y, p))
    out["log_loss"] = float(log_loss(y, np.clip(p, 1e-6, 1 - 1e-6)))
    return out


def _weather_slice(frame) -> dict[str, np.ndarray]:
    ptype = frame["precipitation_type"].astype("object")
    month = frame["month"]
    return {
        "clear": (ptype == "none").to_numpy(),
        "rain": (ptype == "rain").to_numpy(),
        "snow_or_freezing": ptype.isin(["snow", "sleet", "freezingRain"]).to_numpy(),
        "winter": month.isin([12, 1, 2]).to_numpy(),
    }


def slice_metrics(frame, y, p) -> dict:
    y = np.asarray(y).astype(int)
    p = np.asarray(p, dtype=float)
    report = {"overall": binary_metrics(y, p), "by_state": {}, "by_weather": {}, "by_road_class": {}}
    if "state" in frame.columns:
        states = frame["state"].astype(str).to_numpy()
        for state in MODEL_STATES:
            mask = states == state
            report["by_state"][state] = binary_metrics(y[mask], p[mask])
    if "precipitation_type" in frame.columns and "month" in frame.columns:
        for name, mask in _weather_slice(frame).items():
            report["by_weather"][name] = binary_metrics(y[mask], p[mask])
    if "road_type" in frame.columns:
        roads = frame["road_type"].astype(str).to_numpy()
        for road in sorted(set(roads)):
            mask = roads == road
            report["by_road_class"][road] = binary_metrics(y[mask], p[mask])
        report["on_road"] = binary_metrics(y[roads != "unknown"], p[roads != "unknown"])
    return report
