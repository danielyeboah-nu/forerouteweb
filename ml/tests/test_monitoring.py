"""FR-8 NE drift monitoring: PSI, active vs wire-only features, stars, sample reports."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from foreroute_ml.monitor.config import (
    ACTIVE_WIRE_FEATURES,
    OUTPUT_PROBA_COL,
    PSI_THRESHOLD_DEFAULT,
    WIRE_IGNORED_V1,
)
from foreroute_ml.monitor.psi import psi_categorical, psi_column, psi_frame, psi_from_pct, psi_numeric
from foreroute_ml.monitor.reports import run_ne_monitoring
from foreroute_ml.monitor.stars import star_bucket_shift, star_shares
from foreroute_ml.monitor.trigger import evaluate_retrain_trigger, write_trigger_artifacts
from foreroute_ml.monitor.windows import prepare_ne_windows
from foreroute_ml.schema import WIRE_FEATURES
from foreroute_ml.train.features import USE_HISTORY_V1
from foreroute_ml.train.stars import V1_STAR_CUTS, V1_STAR_LEVELS, stars_for_probability


def _wire_frame(n: int, *, seed: int = 0, state: str = "MA") -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    return pd.DataFrame(
        {
            "temperature": rng.normal(10, 5, n),
            "precipitation_type": rng.choice(["none", "rain", "snow"], n),
            "precipitation_intensity": rng.uniform(0, 3, n),
            "wind_speed": rng.uniform(0, 30, n),
            "visibility": rng.uniform(1, 10, n),
            "humidity": rng.uniform(30, 100, n),
            "dew_point": rng.normal(5, 4, n),
            "road_type": rng.choice(["highway", "arterial", "residential"], n),
            "segment_distance_m": np.full(n, 1000.0),
            "lat": rng.uniform(41.0, 45.0, n),
            "lon": rng.uniform(-73.0, -69.0, n),
            "hour_of_day": rng.integers(0, 24, n),
            "day_of_week": rng.integers(0, 7, n),
            "month": rng.integers(1, 13, n),
            "prior_year_crash_count": rng.integers(0, 20, n),
            "state": state,
            "label_all": rng.integers(0, 2, n),
        }
    )


def test_use_history_v1_false_excludes_prior_year_from_active():
    assert USE_HISTORY_V1 is False
    assert "prior_year_crash_count" in WIRE_FEATURES
    assert "prior_year_crash_count" in WIRE_IGNORED_V1
    assert "prior_year_crash_count" not in ACTIVE_WIRE_FEATURES
    assert len(ACTIVE_WIRE_FEATURES) == 14
    assert len(WIRE_FEATURES) == 15


def test_psi_threshold_single_source_of_truth():
    assert PSI_THRESHOLD_DEFAULT == 0.25


def test_psi_identical_distributions_near_zero():
    rng = np.random.default_rng(7)
    values = rng.normal(size=2000)
    ref = pd.Series(values)
    cur = pd.Series(values.copy())
    assert psi_numeric(ref, cur).psi < 0.01
    cats = pd.Series(rng.choice(["a", "b", "c"], size=2000))
    assert psi_categorical(cats, cats.copy()).psi < 0.01


def test_psi_injected_drift_crosses_threshold():
    rng = np.random.default_rng(11)
    ref = pd.Series(rng.normal(0.0, 1.0, size=3000))
    cur = pd.Series(rng.normal(2.5, 1.0, size=3000))
    result = psi_numeric(ref, cur)
    assert result.status == "ok"
    assert result.psi > PSI_THRESHOLD_DEFAULT


def test_psi_from_pct_known_value():
    ref = np.asarray([0.5, 0.5])
    cur = np.asarray([0.8, 0.2])
    expected = (0.8 - 0.5) * np.log(0.8 / 0.5) + (0.2 - 0.5) * np.log(0.2 / 0.5)
    assert abs(psi_from_pct(ref, cur) - expected) < 1e-9


def test_psi_constant_reference_shift_is_nonzero():
    ref = pd.Series(np.ones(500))
    cur = pd.Series(np.full(500, 5.0))
    result = psi_numeric(ref, cur)
    assert result.status == "ok"
    assert result.psi is not None
    assert result.psi > PSI_THRESHOLD_DEFAULT


def test_psi_all_missing_flagged_no_data():
    ref = pd.Series([np.nan, np.nan, np.nan])
    cur = pd.Series([np.nan, np.nan])
    result = psi_numeric(ref, cur)
    assert result.status == "no_data"
    assert result.psi is None

    empty = psi_numeric(pd.Series(dtype=float), pd.Series(dtype=float))
    assert empty.status == "no_data"
    assert empty.psi is None


def test_psi_numeric_missing_value_jump():
    ref = pd.Series(np.linspace(0.0, 1.0, 200))
    cur = ref.copy()
    cur.iloc[:100] = np.nan
    result = psi_numeric(ref, cur)
    assert result.status == "ok"
    assert result.missing_rate_ref == pytest.approx(0.0)
    assert result.missing_rate_cur == pytest.approx(0.5)
    assert result.psi > 0.0


def test_active_vs_wire_only_feature_handling():
    ref = _wire_frame(800, seed=1, state="ME")
    cur = ref.copy()
    cur["prior_year_crash_count"] = cur["prior_year_crash_count"] + 50
    ref[OUTPUT_PROBA_COL] = np.full(len(ref), 0.2)
    cur[OUTPUT_PROBA_COL] = np.full(len(cur), 0.2)

    decision = evaluate_retrain_trigger(ref, cur, psi_threshold=PSI_THRESHOLD_DEFAULT)
    assert decision.trigger is False
    assert "prior_year_crash_count" not in decision.overall_psi
    assert "prior_year_crash_count" in decision.wire_quality_psi
    assert decision.wire_quality_psi["prior_year_crash_count"] > PSI_THRESHOLD_DEFAULT

    cur2 = ref.copy()
    cur2["temperature"] = cur2["temperature"] + 15
    cur2[OUTPUT_PROBA_COL] = ref[OUTPUT_PROBA_COL]
    decision2 = evaluate_retrain_trigger(ref, cur2, psi_threshold=PSI_THRESHOLD_DEFAULT)
    assert decision2.trigger is True
    assert "temperature" in decision2.breached


def test_output_probability_drift_triggers():
    ref = _wire_frame(600, seed=2, state="CT")
    cur = ref.copy()
    ref[OUTPUT_PROBA_COL] = np.clip(np.random.default_rng(2).beta(2, 5, len(ref)), 0, 1)
    cur[OUTPUT_PROBA_COL] = np.clip(np.random.default_rng(3).beta(8, 2, len(cur)), 0, 1)
    decision = evaluate_retrain_trigger(ref, cur, psi_threshold=PSI_THRESHOLD_DEFAULT)
    assert decision.output_psi > PSI_THRESHOLD_DEFAULT
    assert OUTPUT_PROBA_COL in decision.breached
    assert decision.trigger is True


def test_per_state_slicing():
    frames = []
    for i, state in enumerate(["ME", "MA", "CT", "VT", "RI"]):
        block = _wire_frame(400, seed=10 + i, state=state)
        frames.append(block)
    ref = pd.concat(frames, ignore_index=True)
    cur = ref.copy()
    mask = cur["state"] == "MA"
    cur.loc[mask, "temperature"] = cur.loc[mask, "temperature"] + 20
    ref[OUTPUT_PROBA_COL] = 0.25
    cur[OUTPUT_PROBA_COL] = 0.25
    decision = evaluate_retrain_trigger(ref, cur, psi_threshold=PSI_THRESHOLD_DEFAULT)
    assert decision.per_state["MA"]["trigger"] is True
    assert decision.per_state["MA"]["max_feature"] == "temperature"
    assert decision.per_state["VT"]["trigger"] is False
    assert set(decision.per_state) == {"ME", "MA", "CT", "VT", "RI"}


def test_missing_state_markdown_and_json(tmp_path):
    frames = [_wire_frame(200, seed=20 + i, state=state) for i, state in enumerate(["ME", "MA", "CT", "VT"])]
    ref = pd.concat(frames, ignore_index=True)
    cur = ref.copy()
    ref[OUTPUT_PROBA_COL] = 0.2
    cur[OUTPUT_PROBA_COL] = 0.2
    decision = evaluate_retrain_trigger(ref, cur, psi_threshold=PSI_THRESHOLD_DEFAULT)
    assert decision.per_state["RI"]["skipped"] is True
    assert decision.per_state["RI"]["reference_n"] == 0
    assert decision.per_state["RI"]["current_n"] == 0

    paths = write_trigger_artifacts(decision, tmp_path)
    payload = json.loads(paths["json"].read_text())
    assert payload["per_state"]["RI"]["skipped"] is True
    md = paths["markdown"].read_text()
    assert "`RI`: skipped" in md
    assert "0 rows" in md or "absent" in md


def test_q26_nine_half_star_bucket_drift_summary():
    assert set(V1_STAR_LEVELS) == {5.0, 4.5, 4.0, 3.5, 3.0, 2.5, 2.0, 1.5, 1.0}
    assert len(V1_STAR_LEVELS) == 9
    assert V1_STAR_CUTS == (0.0705, 0.1053, 0.1354, 0.1822, 0.2418, 0.3111, 0.3967, 0.5121)
    # One probability near the center of each half-star band.
    midpoints = [0.03, 0.09, 0.12, 0.16, 0.21, 0.27, 0.35, 0.45, 0.70]
    assert [stars_for_probability(p) for p in midpoints] == [5.0, 4.5, 4.0, 3.5, 3.0, 2.5, 2.0, 1.5, 1.0]
    shares = star_shares(midpoints)
    assert set(shares) == {f"{level:.1f}" for level in V1_STAR_LEVELS}
    assert all(v == pytest.approx(1 / 9) for v in shares.values())
    shift = star_bucket_shift(midpoints, [0.9] * 9)
    assert set(shift["levels"]) == set(V1_STAR_LEVELS)
    assert len(shift["levels"]) == 9
    assert shift["current_shares"]["1.0"] == pytest.approx(1.0)
    assert shift["total_variation"] > 0.0
    assert shift["cuts"] == list(V1_STAR_CUTS)


def test_end_to_end_sample_report_generation(tmp_path):
    result = run_ne_monitoring(
        sample=True,
        out_dir=tmp_path,
        psi_threshold=PSI_THRESHOLD_DEFAULT,
        seed=42,
        write_reports=True,
        write_trigger=True,
    )
    decision = result["decision"]
    assert decision.reference_n > 0 and decision.current_n > 0
    assert set(decision.per_state) == {"ME", "MA", "CT", "VT", "RI"}
    assert "prior_year_crash_count" in decision.wire_ignored_features
    assert "prior_year_crash_count" not in decision.active_features
    assert (tmp_path / "retrain_trigger.json").exists()
    assert (tmp_path / "retrain_trigger.md").exists()
    payload = json.loads((tmp_path / "retrain_trigger.json").read_text())
    assert "star_bucket_shift" in payload
    assert set(payload["star_bucket_shift"]["levels"]) == set(V1_STAR_LEVELS)
    assert len(payload["star_bucket_shift"]["levels"]) == 9
    for name in (
        "01_data_drift.html",
        "02_data_quality.html",
        "03_output_drift.html",
        "04_classification_performance.html",
    ):
        path = tmp_path / name
        assert path.exists(), name
        assert path.stat().st_size > 1_000


def test_prepare_ne_windows_sample_scores_proba():
    prepared = prepare_ne_windows(sample=True, seed=42, n_estimators=30)
    assert OUTPUT_PROBA_COL in prepared["reference"].columns
    assert prepared["reference"][OUTPUT_PROBA_COL].between(0, 1).all()
    assert "state" in prepared["current"].columns


def test_psi_frame_skips_missing_columns():
    ref = pd.DataFrame({"temperature": [1.0, 2.0, 3.0], "wind_speed": [4.0, 5.0, 6.0]})
    cur = pd.DataFrame({"temperature": [1.1, 2.1, 3.1]})
    out = psi_frame(ref, cur, ["temperature", "wind_speed", "missing"])
    assert "temperature" in out
    assert out["temperature"].status == "ok"
    assert "wind_speed" not in out


def test_no_data_column_appears_in_decision_notes():
    ref = _wire_frame(100, seed=3, state="VT")
    cur = ref.copy()
    ref["visibility"] = np.nan
    cur["visibility"] = np.nan
    ref[OUTPUT_PROBA_COL] = 0.2
    cur[OUTPUT_PROBA_COL] = 0.2
    decision = evaluate_retrain_trigger(ref, cur, psi_threshold=PSI_THRESHOLD_DEFAULT)
    assert "visibility" in decision.no_data_columns
    assert "visibility" not in decision.overall_psi
    assert any("no_data" in note for note in decision.notes)
