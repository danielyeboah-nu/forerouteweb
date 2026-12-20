"""Derived physics and time features. Computed inside the serialized pipeline."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

from ..schema import WIRE_FEATURES

# Day-of-month is not on the wire, so solar elevation uses the 15th.
_MONTH_MID_DOY = {
    1: 15,
    2: 46,
    3: 74,
    4: 105,
    5: 135,
    6: 166,
    7: 196,
    8: 227,
    9: 258,
    10: 288,
    11: 319,
    12: 349,
}
_WINTER_MONTHS = {11, 12, 1, 2}
_COMMUTE_HOURS = {7, 8, 9, 16, 17, 18}
_LIQUID_OR_MIXED = {"rain", "sleet", "freezingRain"}

# v1 drops prior_year_crash_count from the model because under corridor negatives its
# SHAP direction inverts in Gate 1; the column stays on the 15-column wire and is ignored.
USE_HISTORY_V1 = False


def solar_elevation_deg(lat, lon, month, hour) -> np.ndarray:
    """Deterministic solar elevation (degrees) from local hour and month.

    Longitude is corrected to the America/New_York standard meridian (-75°).
    No external ephemeris, so train and serve stay identical.
    """
    lat_a = np.asarray(lat, dtype=float)
    lon_a = np.asarray(lon, dtype=float)
    month_a = np.asarray(month, dtype=float)
    hour_a = np.asarray(hour, dtype=float)
    doy = np.array([_MONTH_MID_DOY.get(int(m), 180) if np.isfinite(m) else np.nan for m in month_a], dtype=float)
    decl = np.deg2rad(23.44) * np.sin(2 * np.pi * (doy - 81.0) / 365.0)
    lat_r = np.deg2rad(lat_a)
    solar_time = hour_a + (lon_a - (-75.0)) / 15.0
    hour_angle = np.deg2rad(15.0 * (solar_time - 12.0))
    sin_el = np.sin(lat_r) * np.sin(decl) + np.cos(lat_r) * np.cos(decl) * np.cos(hour_angle)
    return np.rad2deg(np.arcsin(np.clip(sin_el, -1.0, 1.0)))


def _as_wire_frame(X, columns=None) -> pd.DataFrame:
    if isinstance(X, pd.DataFrame):
        missing = [c for c in WIRE_FEATURES if c not in X.columns]
        if missing:
            raise ValueError(f"wire payload missing {missing}")
        frame = X.loc[:, list(WIRE_FEATURES)].copy()
    else:
        arr = np.asarray(X)
        if arr.ndim != 2 or arr.shape[1] != len(WIRE_FEATURES):
            raise ValueError(f"expected {len(WIRE_FEATURES)} wire columns, got shape {getattr(arr, 'shape', None)}")
        names = list(columns) if columns is not None else list(WIRE_FEATURES)
        frame = pd.DataFrame(arr, columns=names)
        frame = frame.loc[:, list(WIRE_FEATURES)]
    frame["precipitation_type"] = (
        frame["precipitation_type"].astype("object").replace({"freezing_rain": "freezingRain"})
    )
    frame["road_type"] = frame["road_type"].astype("object")
    return frame


class DerivedFeatureTransformer(BaseEstimator, TransformerMixin):
    """15-column wire in, model matrix out. Flags select ablation groups."""

    def __init__(
        self,
        use_lat_lon: bool = True,
        physics: bool = True,
        time_features: bool = True,
        log_history: bool = True,
        use_history: bool = USE_HISTORY_V1,
    ):
        self.use_lat_lon = use_lat_lon
        self.physics = physics
        self.time_features = time_features
        self.log_history = log_history
        self.use_history = use_history

    def fit(self, X, y=None):
        frame = _as_wire_frame(X)
        self.feature_names_in_ = np.array(list(WIRE_FEATURES), dtype=object)
        self.n_features_in_ = len(WIRE_FEATURES)
        self.output_columns_ = self.output_columns()
        # Touch a row so a mismatched frame fails at fit, not only at serve.
        _ = len(frame)
        return self

    def numeric_columns(self) -> list[str]:
        return [c for c in self.output_columns() if c not in ("precipitation_type", "road_type")]

    def categorical_columns(self) -> list[str]:
        return ["precipitation_type", "road_type"]

    def output_columns(self) -> list[str]:
        cols = [
            "temperature",
            "precipitation_intensity",
            "wind_speed",
            "visibility",
            "humidity",
            "dew_point",
            "segment_distance_m",
        ]
        if self.use_lat_lon:
            cols.extend(["lat", "lon"])
        cols.extend(["hour_of_day", "day_of_week", "month"])
        if self.use_history:
            cols.append("prior_year_crash_count")
        if self.physics:
            cols.extend(["dew_point_spread", "is_subfreezing", "freeze_precip_risk", "bridge_freeze_risk"])
        if self.time_features:
            cols.extend(
                [
                    "hour_sin",
                    "hour_cos",
                    "dow_sin",
                    "dow_cos",
                    "month_sin",
                    "month_cos",
                    "is_weekend",
                    "is_commute_peak",
                    "is_dark_winter_evening",
                    "solar_elevation_deg",
                ]
            )
        if self.log_history and self.use_history:
            cols.append("log1p_prior_year_crash_count")
        cols.extend(["precipitation_type", "road_type"])
        return cols

    def transform(self, X):
        frame = _as_wire_frame(X, columns=getattr(self, "feature_names_in_", None))
        temp = pd.to_numeric(frame["temperature"], errors="coerce")
        dew = pd.to_numeric(frame["dew_point"], errors="coerce")
        intensity = pd.to_numeric(frame["precipitation_intensity"], errors="coerce")
        humidity = pd.to_numeric(frame["humidity"], errors="coerce")
        wind = pd.to_numeric(frame["wind_speed"], errors="coerce")
        hour = pd.to_numeric(frame["hour_of_day"], errors="coerce")
        dow = pd.to_numeric(frame["day_of_week"], errors="coerce")
        month = pd.to_numeric(frame["month"], errors="coerce")
        history = pd.to_numeric(frame["prior_year_crash_count"], errors="coerce")
        lat = pd.to_numeric(frame["lat"], errors="coerce")
        lon = pd.to_numeric(frame["lon"], errors="coerce")
        ptype = frame["precipitation_type"]
        road = frame["road_type"].astype("object").str.lower()

        out = pd.DataFrame(index=frame.index)
        out["temperature"] = temp
        out["precipitation_intensity"] = intensity
        out["wind_speed"] = wind
        out["visibility"] = pd.to_numeric(frame["visibility"], errors="coerce")
        out["humidity"] = humidity
        out["dew_point"] = dew
        out["segment_distance_m"] = pd.to_numeric(frame["segment_distance_m"], errors="coerce")
        out["lat"] = lat
        out["lon"] = lon
        out["hour_of_day"] = hour
        out["day_of_week"] = dow
        out["month"] = month
        if self.use_history:
            out["prior_year_crash_count"] = history

        spread = temp - dew
        if self.physics:
            liquid = ptype.isin(list(_LIQUID_OR_MIXED))
            near_freeze = temp <= 2
            # Liquid/mixed precip in the near-freezing band (includes subfreezing).
            freeze = near_freeze & liquid & (intensity > 0)
            moisture = (intensity > 0) | (humidity >= 80) | (spread <= 2)
            windy = wind >= 20
            bridge = (road == "bridge") & near_freeze & (moisture | windy)
            out["dew_point_spread"] = spread
            out["is_subfreezing"] = _flag(temp <= 0, temp.notna())
            out["freeze_precip_risk"] = _flag(freeze.fillna(False), temp.notna())
            out["bridge_freeze_risk"] = _flag(bridge.fillna(False), temp.notna())

        if self.time_features:
            hour_rad = 2 * np.pi * hour / 24.0
            dow_rad = 2 * np.pi * dow / 7.0
            month_rad = 2 * np.pi * month / 12.0
            solar = solar_elevation_deg(lat, lon, month, hour)
            winter = month.isin(list(_WINTER_MONTHS))
            evening = (hour >= 16) & (hour <= 20)
            dark = solar < 0
            out["hour_sin"] = np.sin(hour_rad)
            out["hour_cos"] = np.cos(hour_rad)
            out["dow_sin"] = np.sin(dow_rad)
            out["dow_cos"] = np.cos(dow_rad)
            out["month_sin"] = np.sin(month_rad)
            out["month_cos"] = np.cos(month_rad)
            out["is_weekend"] = _flag(dow >= 5, dow.notna())
            out["is_commute_peak"] = _flag((dow < 5) & hour.isin(list(_COMMUTE_HOURS)), hour.notna() & dow.notna())
            out["is_dark_winter_evening"] = _flag(winter & evening & dark, month.notna() & hour.notna())
            out["solar_elevation_deg"] = solar

        if self.log_history and self.use_history:
            out["log1p_prior_year_crash_count"] = np.log1p(history.clip(lower=0))

        out["precipitation_type"] = ptype.where(ptype.notna(), np.nan)
        out["road_type"] = road.where(road.notna(), np.nan)
        cols = self.output_columns_ if hasattr(self, "output_columns_") else self.output_columns()
        return out.loc[:, cols].reset_index(drop=True)

    def get_feature_names_out(self, input_features=None):
        return np.array(self.output_columns(), dtype=object)


def _flag(mask: pd.Series, valid: pd.Series) -> pd.Series:
    values = mask.fillna(False).astype(float)
    return values.where(valid, np.nan)


ABLATION_VARIANTS = {
    "base_15": dict(use_lat_lon=True, physics=False, time_features=False, log_history=False, use_history=False),
    "plus_derived_physics": dict(use_lat_lon=True, physics=True, time_features=False, log_history=False, use_history=False),
    "plus_derived_time": dict(use_lat_lon=True, physics=False, time_features=True, log_history=False, use_history=False),
    "plus_log_history": dict(use_lat_lon=True, physics=False, time_features=False, log_history=True, use_history=True),
    "minus_lat_lon": dict(use_lat_lon=False, physics=False, time_features=False, log_history=False, use_history=False),
    "full_with_lat_lon": dict(
        use_lat_lon=True, physics=True, time_features=True, log_history=True, use_history=USE_HISTORY_V1
    ),
    "full_without_lat_lon": dict(
        use_lat_lon=False, physics=True, time_features=True, log_history=True, use_history=USE_HISTORY_V1
    ),
}
