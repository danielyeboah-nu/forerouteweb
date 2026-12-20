"""End-to-end FR-7 run on the synthetic fixture."""
import json

import numpy as np
import pandas as pd

from foreroute_ml.audit import boston_training_hours
from foreroute_ml.train.models import make_estimator, make_pipeline
from foreroute_ml.train.run import run_experiment
from foreroute_ml.train.synthetic import make_synthetic_frame
from foreroute_ml.schema import WIRE_FEATURES


def test_boston_audit_path_is_under_ml_data():
    profile = boston_training_hours()
    assert profile["positives"] > 0
    assert profile["file"] == "ml/data/boston_crash_dataset.csv"
    assert "repo" not in profile["file"]


def test_sample_training_calibration_ablation_and_gates(tmp_path):
    frame = make_synthetic_frame(seed=42, grid=4)
    for split in ("train", "train_holdout", "test", "test_in_block"):
        assert (frame["split"] == split).any(), split
    result = run_experiment(
        frame,
        tmp_path,
        sample=True,
        seed=42,
        models=("logreg", "histgb"),
        n_estimators=40,
        save_mlflow=False,
        data_origin="synthetic_fixture",
        shap_rows=80,
    )
    benchmark = json.loads((tmp_path / "benchmark.json").read_text())
    gates = json.loads((tmp_path / "shap_gates.json").read_text())
    assert benchmark["synthetic"] is True
    assert "Synthetic fixture" in (tmp_path / "benchmark.md").read_text()
    assert benchmark["selection_split"] == "train_holdout"
    assert set(benchmark["ablation"]) >= {
        "base_15",
        "plus_derived_physics",
        "plus_derived_time",
        "plus_log_history",
        "minus_lat_lon",
    }
    for payload in benchmark["models"].values():
        assert payload["calibration"]["fit_split"] == "train_holdout"
        assert payload["splits"]["test"]["pr_auc"] is not None
        assert payload["splits"]["test_in_block"]["n"] > 0
    report_gates = gates["gates"]
    assert set(report_gates) == {"gate_1_global", "gate_2_border", "gate_3_stability", "gate_4_parity"}
    for name in report_gates:
        assert report_gates[name]["passed"] is True, name
    assert report_gates["gate_4_parity"]["passed"] is True
    assert report_gates["gate_4_parity"]["max_abs_diff_reloaded"] <= 1e-6
    assert report_gates["gate_2_border"]["action"] in {"keep_lat_lon", "drop_lat_lon"}
    assert benchmark["boston_baseline"]["quoted_random_split_roc_auc"] == 0.6506
    assert benchmark["boston_baseline"]["rescored"] is False
    assert result["benchmark"]["data_origin"] == "synthetic_fixture"


def test_xgboost_and_histgb_fit_on_a_tiny_frame():
    rng = np.random.default_rng(1)
    n = 80
    frame = pd.DataFrame({col: rng.normal(size=n) for col in WIRE_FEATURES})
    frame["precipitation_type"] = rng.choice(["none", "rain", "snow"], size=n)
    frame["road_type"] = rng.choice(["highway", "arterial", "bridge"], size=n)
    frame["hour_of_day"] = rng.integers(0, 24, size=n)
    frame["day_of_week"] = rng.integers(0, 7, size=n)
    frame["month"] = rng.integers(1, 13, size=n)
    frame["prior_year_crash_count"] = rng.integers(0, 10, size=n)
    y = (frame["temperature"] + frame["precipitation_intensity"] > 0).astype(int).to_numpy()
    variant = dict(use_lat_lon=True, physics=True, time_features=True, log_history=True)
    for name in ("xgboost", "histgb"):
        pipe = make_pipeline(make_estimator(name, y, seed=1, n_estimators=8), variant=variant)
        pipe.fit(frame, y)
        proba = pipe.predict_proba(frame.iloc[:5])[:, 1]
        assert proba.shape == (5,)
        assert np.all((proba >= 0) & (proba <= 1))
