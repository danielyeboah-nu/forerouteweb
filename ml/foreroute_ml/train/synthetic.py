"""Deterministic fixture with the 15-column wire schema and FR-6 splits.

The label is a noisy function of freezing precipitation, bridge freeze, crash
history, and dark winter evenings. It does not depend on state, so lat/lon is
not a reporting-rate proxy in this fixture.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..splits import assign_splits

_ORIGINS = {
    "ME": (44.80, -69.50),
    "VT": (43.80, -72.80),
    "MA": (42.00, -71.40),
    "CT": (41.30, -73.20),
    "RI": (41.55, -71.30),
}
_STAMPS = (
    "2023-01-16 18:00:00",
    "2023-07-16 12:00:00",
    "2023-11-08 08:00:00",
    "2024-02-12 17:00:00",
    "2024-06-04 15:00:00",
    "2024-12-11 07:00:00",
    "2025-01-21 18:00:00",
    "2025-03-05 08:00:00",
    "2025-07-09 12:00:00",
    "2025-12-02 19:00:00",
)


def make_synthetic_frame(seed: int = 42, grid: int = 4) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for state, (lat0, lon0) in _ORIGINS.items():
        for i in range(grid):
            for j in range(grid):
                lat = lat0 + i * 0.07
                lon = lon0 + j * 0.07
                for stamp in _STAMPS:
                    rows.append((state, lat, lon, stamp))
    base = pd.DataFrame(rows, columns=["state", "lat", "lon", "local_ts"])
    base["local_ts"] = pd.to_datetime(base["local_ts"]).dt.tz_localize("America/New_York")
    base["utc_ts"] = base["local_ts"].dt.tz_convert("UTC")
    n = len(base)
    hour = base["local_ts"].dt.hour.to_numpy()
    month = base["local_ts"].dt.month.to_numpy()
    dow = base["local_ts"].dt.dayofweek.to_numpy()
    winter = np.isin(month, [11, 12, 1, 2])
    temp = np.where(winter, rng.normal(-2.0, 3.0, n), rng.normal(16.0, 4.0, n))
    intensity = rng.choice([0.0, 0.4, 1.5, 4.0], size=n, p=[0.45, 0.2, 0.2, 0.15])
    ptype = np.array(["none"] * n, dtype=object)
    wet = intensity > 0
    ptype[wet & (temp > 2)] = "rain"
    cold_wet = wet & (temp <= 2)
    ptype[cold_wet] = rng.choice(["rain", "sleet", "freezingRain", "snow"], size=int(cold_wet.sum()))
    road = rng.choice(
        ["highway", "arterial", "residential", "bridge", "tunnel"],
        size=n,
        p=[0.15, 0.35, 0.30, 0.15, 0.05],
    )
    history = rng.integers(0, 25, size=n)
    humidity = np.clip(rng.normal(75, 12, n), 20, 100)
    wind = np.clip(rng.normal(18, 8, n), 0, 80)
    dew = temp - rng.uniform(0.5, 8.0, n)
    # Occasional low visibility without inventing a fog precip type.
    foggy = (~wet) & winter & (rng.random(n) < 0.05)
    visibility = np.where(foggy, rng.uniform(0.2, 2.0, n), np.where(wet, rng.uniform(2.0, 10.0, n), 10.0))

    liquid = np.isin(ptype, ["rain", "sleet", "freezingRain"])
    freeze = (temp <= 2) & liquid & (intensity > 0)
    bridge_freeze = (road == "bridge") & (temp <= 2) & ((intensity > 0) | (humidity >= 80) | (wind >= 20))
    dark = winter & (hour >= 16) & (hour <= 20)
    logit = -1.5 + 2.4 * freeze + 1.8 * bridge_freeze + 0.55 * np.log1p(history) + 0.9 * dark
    prob = 1.0 / (1.0 + np.exp(-logit))
    label = (rng.random(n) < prob).astype(int)

    frame = base.copy()
    frame["temperature"] = temp
    frame["precipitation_type"] = ptype
    frame["precipitation_intensity"] = intensity
    frame["wind_speed"] = wind
    frame["visibility"] = visibility
    frame["humidity"] = humidity
    frame["dew_point"] = dew
    frame["road_type"] = road
    frame["segment_distance_m"] = 1000.0
    frame["hour_of_day"] = hour.astype(int)
    frame["day_of_week"] = dow.astype(int)
    frame["month"] = month.astype(int)
    frame["prior_year_crash_count"] = history.astype(int)
    frame["label_all"] = label
    frame["is_negative"] = label == 0
    frame = assign_splits(frame)
    return frame.reset_index(drop=True)
