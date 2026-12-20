"""Derived features stay inside the pipeline and ignore column order."""
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from foreroute_ml.schema import WIRE_FEATURES
from foreroute_ml.train.features import DerivedFeatureTransformer, solar_elevation_deg
from foreroute_ml.train.models import make_pipeline


def _row(**overrides):
    base = {
        "temperature": 5.0,
        "precipitation_type": "none",
        "precipitation_intensity": 0.0,
        "wind_speed": 5.0,
        "visibility": 10.0,
        "humidity": 50.0,
        "dew_point": 0.0,
        "road_type": "arterial",
        "segment_distance_m": 1000.0,
        "lat": 42.3,
        "lon": -71.1,
        "hour_of_day": 12,
        "day_of_week": 2,
        "month": 7,
        "prior_year_crash_count": 0,
    }
    base.update(overrides)
    return base


def test_physics_time_and_history_formulas():
    frame = pd.DataFrame(
        [
            _row(temperature=-5, dew_point=-7, precipitation_type="freezingRain", precipitation_intensity=1.5, road_type="bridge", humidity=90, wind_speed=25, hour_of_day=18, day_of_week=0, month=1, prior_year_crash_count=9),
            _row(temperature=1.5, dew_point=0.0, precipitation_type="rain", precipitation_intensity=0.4, road_type="highway", hour_of_day=8, day_of_week=5, month=1),
            _row(temperature=18, precipitation_type="none", precipitation_intensity=0, road_type="residential", hour_of_day=12, month=7, prior_year_crash_count=0),
            _row(temperature=-1, precipitation_type="freezing_rain", precipitation_intensity=2, road_type="Bridge", humidity=40, wind_speed=0, dew_point=-10, hour_of_day=18, month=1),
        ]
    )
    out = DerivedFeatureTransformer(use_history=True).fit_transform(frame)
    assert list(out.columns[:2]) == ["temperature", "precipitation_intensity"]
    assert out.loc[0, "dew_point_spread"] == 2.0
    assert out.loc[0, "is_subfreezing"] == 1
    assert out.loc[0, "freeze_precip_risk"] == 1
    assert out.loc[0, "bridge_freeze_risk"] == 1
    assert out.loc[0, "is_commute_peak"] == 1
    assert out.loc[0, "is_dark_winter_evening"] == 1
    assert out.loc[0, "prior_year_crash_count"] == 9
    assert out.loc[0, "log1p_prior_year_crash_count"] == np.log1p(9)
    assert out.loc[1, "freeze_precip_risk"] == 1
    assert out.loc[1, "is_subfreezing"] == 0
    assert out.loc[1, "is_weekend"] == 1
    assert out.loc[1, "is_commute_peak"] == 0
    assert out.loc[2, "freeze_precip_risk"] == 0
    assert out.loc[2, "bridge_freeze_risk"] == 0
    assert out.loc[2, "is_dark_winter_evening"] == 0
    assert out.loc[3, "precipitation_type"] == "freezingRain"
    assert out.loc[3, "road_type"] == "bridge"
    assert out.loc[3, "freeze_precip_risk"] == 1
    winter_night = solar_elevation_deg([42.3], [-71.1], [1], [18])[0]
    summer_noon = solar_elevation_deg([42.3], [-71.1], [7], [12])[0]
    assert winter_night < 0
    assert summer_noon > 0


def test_column_order_parity_and_ablation_flags():
    rng = np.random.default_rng(0)
    rows = [_row(temperature=float(t), prior_year_crash_count=int(h), precipitation_intensity=float(p)) for t, h, p in rng.normal(size=(40, 3))]
    frame = pd.DataFrame(rows)
    frame["precipitation_type"] = np.where(frame["temperature"] < 0, "snow", "none")
    y = (frame["temperature"] < 0).astype(int).to_numpy()
    pipe = make_pipeline(
        LogisticRegression(max_iter=200),
        variant=dict(use_lat_lon=True, physics=True, time_features=True, log_history=True, use_history=True),
        scale_numeric=True,
    )
    pipe.fit(frame[list(WIRE_FEATURES)], y)
    shuffled = frame[list(reversed(WIRE_FEATURES))]
    a = pipe.predict_proba(frame[list(WIRE_FEATURES)])[:, 1]
    b = pipe.predict_proba(shuffled)[:, 1]
    np.testing.assert_allclose(a, b, atol=1e-8)
    base = DerivedFeatureTransformer(physics=False, time_features=False, log_history=False).fit_transform(frame)
    assert "freeze_precip_risk" not in base.columns
    assert list(base.columns)[-2:] == ["precipitation_type", "road_type"]
    dropped = DerivedFeatureTransformer(use_lat_lon=False, physics=False, time_features=False, log_history=False)
    assert "lat" not in dropped.output_columns()
    assert len(WIRE_FEATURES) == 15


def test_v1_default_omits_history_and_ignores_wire_perturbation():
    frame = pd.DataFrame([_row(prior_year_crash_count=3), _row(prior_year_crash_count=12)])
    default = DerivedFeatureTransformer().fit_transform(frame)
    assert not any("prior_year_crash_count" in c for c in default.columns)
    bumped = frame.copy()
    bumped["prior_year_crash_count"] = bumped["prior_year_crash_count"] + 50
    again = DerivedFeatureTransformer().fit_transform(bumped)
    pd.testing.assert_frame_equal(default, again)
