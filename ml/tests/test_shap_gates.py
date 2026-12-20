"""Gate logic on crafted matrices, independent of a fitted model."""
import numpy as np
import pandas as pd

from foreroute_ml.train.calibrate import select_calibrator
from foreroute_ml.train.gates import (
    border_discontinuity,
    gate_global,
    gate_stability,
    lat_lon_guardrail,
    top_k_reasons,
)


def test_gate1_crash_history_not_in_model_passes():
    names = ["num__freeze_precip_risk", "num__bridge_freeze_risk", "num__temperature"]
    matrix = np.array(
        [
            [0, 0, 10],
            [1, 1, -4],
            [0, 1, 1],
            [1, 0, -1],
            [0, 0, 8],
            [1, 1, -6],
            [0, 1, 2],
            [1, 0, -2],
        ],
        dtype=float,
    )
    report = gate_global(names, matrix, matrix.copy())
    assert report["passed"]
    assert report["directional"]["crash_history"] == {
        "passed": True,
        "best": None,
        "status": "not_in_model",
    }


def test_gate1_direction_and_lookup_share():
    names = [
        "num__freeze_precip_risk",
        "num__bridge_freeze_risk",
        "num__log1p_prior_year_crash_count",
        "num__temperature",
    ]
    matrix = np.array(
        [
            [0, 0, 0, 10],
            [1, 1, 4, -4],
            [0, 1, 1, 1],
            [1, 0, 3, -1],
            [0, 0, 2, 8],
            [1, 1, 5, -6],
            [0, 1, 0.5, 2],
            [1, 0, 2, -2],
        ],
        dtype=float,
    )
    passed = gate_global(names, matrix, matrix.copy())
    assert passed["passed"]
    assert passed["lookup_share"] < 0.90
    flipped = matrix.copy()
    flipped[:, 0] *= -1
    failed = gate_global(names, matrix, flipped)
    assert failed["directional"]["freezing_precipitation"]["passed"] is False


def test_border_proxy_and_guardrail_drop():
    lat = np.array([42.00, 42.01, 42.02, 42.00, 42.01, 42.02, 45.0, 45.01])
    lon = np.array([-71.0, -71.0, -71.0, -71.05, -71.05, -71.05, -69.0, -69.0])
    state = np.array(["MA", "MA", "MA", "RI", "RI", "RI", "ME", "ME"])
    geo = np.array([5, 5, 5, -5, -5, -5, 0, 0], dtype=float)
    border = border_discontinuity(lat, lon, state, geo, border_deg=0.2, min_side=3)
    assert border["score"] is not None and border["score"] > 2.5
    fired = lat_lon_guardrail(
        {"pr_auc": 0.60, "roc_auc": 0.62},
        {"pr_auc": 0.70, "roc_auc": 0.74},
        border,
    )
    assert fired["degrades_unseen_blocks"] is True
    assert fired["action"] == "drop_lat_lon"
    assert fired["passed"] is False
    kept = lat_lon_guardrail(
        {"pr_auc": 0.72, "roc_auc": 0.75},
        {"pr_auc": 0.71, "roc_auc": 0.74},
        {"score": None, "n_border_points": 0, "pairs": []},
    )
    assert kept["action"] == "keep_lat_lon"
    assert kept["passed"] is True


def test_stability_and_reason_codes_are_deterministic():
    names = ["num__temperature", "num__visibility", "cat__road_type_bridge"]
    base = np.array([0.2, 0.5, 0.1])
    shap_values = np.vstack([base, base * 1.1, base * 0.9, base * 1.2])
    frame = pd.DataFrame(
        {
            "state": ["MA", "MA", "CT", "CT"],
            "precipitation_type": ["none", "rain", "none", "rain"],
        }
    )
    report = gate_stability(frame, names, shap_values, min_rows=2)
    assert report["passed"]
    assert report["median_spearman"] == 1.0
    reasons = top_k_reasons(np.array([0.1, -0.4, 0.4]), names, k=2)
    assert reasons == top_k_reasons(np.array([0.1, -0.4, 0.4]), names, k=2)
    assert reasons[0]["code"] in {"visibility", "bridge"}


def test_calibrator_fit_does_not_require_a_test_split():
    rng = np.random.default_rng(0)
    raw = rng.random(80)
    y = (raw + rng.normal(0, 0.1, 80) > 0.5).astype(int)
    _cal, method, report = select_calibrator(raw, y)
    assert method in {"none", "isotonic", "sigmoid"}
    assert report["fit_split"] == "train_holdout"
    assert "test" not in report["fit_split"]
