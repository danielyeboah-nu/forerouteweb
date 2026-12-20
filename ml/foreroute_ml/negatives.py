"""Negative sampling (CONTRACT §2.7, Boston method generalized)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import (
    DEFAULT_SEED,
    NEGATIVE_COLLISION_HOURS,
    NEGATIVE_COLLISION_M,
    NEGATIVE_JITTER_DEG,
    NEGATIVE_RATIO,
    STATES,
)

EARTH_M = 6_371_000.0


def _haversine_m(lat1, lon1, lat2, lon2) -> np.ndarray:
    rlat1, rlon1, rlat2, rlon2 = map(np.radians, [lat1, lon1, lat2, lon2])
    dlat = rlat2 - rlat1
    dlon = rlon2 - rlon1
    a = np.sin(dlat / 2) ** 2 + np.cos(rlat1) * np.cos(rlat2) * np.sin(dlon / 2) ** 2
    return 2 * EARTH_M * np.arcsin(np.sqrt(a))


class _CollisionIndex:
    """Grid + time-bucket index for ±hours / radius_m collision tests."""

    def __init__(self, crashes: pd.DataFrame, radius_m: float, hours: float):
        self.radius_m = radius_m
        self.hours = hours
        self.cell_deg = max((radius_m / EARTH_M) * (180 / np.pi), 0.001)
        self.hour_bucket = max(hours, 1.0)
        self.lat = crashes["lat"].to_numpy(dtype=float)
        self.lon = crashes["lon"].to_numpy(dtype=float)
        self.ts = pd.to_datetime(crashes["utc_ts"], utc=True).astype("int64").to_numpy()
        self.buckets: dict[tuple[int, int, int], list[int]] = {}
        for i, (la, lo, t) in enumerate(zip(self.lat, self.lon, self.ts)):
            if np.isnan(la) or np.isnan(lo):
                continue
            key = self._key(la, lo, t)
            self.buckets.setdefault(key, []).append(i)

    def _key(self, lat: float, lon: float, ts_ns: int) -> tuple[int, int, int]:
        return (
            int(np.floor(lat / self.cell_deg)),
            int(np.floor(lon / self.cell_deg)),
            int(np.floor((ts_ns / 1e9) / 3600.0 / self.hour_bucket)),
        )

    def collides(self, lat: float, lon: float, utc_ts: pd.Timestamp) -> bool:
        ts_ns = int(pd.Timestamp(utc_ts).value)
        la_i = int(np.floor(lat / self.cell_deg))
        lo_i = int(np.floor(lon / self.cell_deg))
        tb = int(np.floor((ts_ns / 1e9) / 3600.0 / self.hour_bucket))
        cand: list[int] = []
        for dla in (-1, 0, 1):
            for dlo in (-1, 0, 1):
                for dtb in (-1, 0, 1):
                    cand.extend(self.buckets.get((la_i + dla, lo_i + dlo, tb + dtb), ()))
        if not cand:
            return False
        idx = np.asarray(cand, dtype=np.int64)
        dist = _haversine_m(lat, lon, self.lat[idx], self.lon[idx])
        dt_h = np.abs(self.ts[idx] - ts_ns) / 1e9 / 3600.0
        return bool(((dist <= self.radius_m) & (dt_h <= self.hours)).any())


def synthesize_negatives(
    positives: pd.DataFrame,
    collision_crashes: pd.DataFrame,
    *,
    ratio: int = NEGATIVE_RATIO,
    seed: int = DEFAULT_SEED,
    jitter_deg: float = NEGATIVE_JITTER_DEG,
    radius_m: float = NEGATIVE_COLLISION_M,
    hours: float = NEGATIVE_COLLISION_HOURS,
    max_attempts_per_neg: int = 40,
) -> pd.DataFrame:
    """3:1 negatives per state × temporal_split stratum; never cross the temporal split."""
    rng = np.random.default_rng(seed)
    index = _CollisionIndex(collision_crashes, radius_m, hours)
    rows = []
    for state in STATES:
        for temporal in ("train", "test"):
            pool = positives[
                (positives["state"] == state) & (positives["temporal_split"] == temporal)
            ]
            if pool.empty:
                continue
            n_neg = int(len(pool) * ratio)
            t_min = pool["utc_ts"].min()
            t_max = pool["utc_ts"].max()
            span_ns = max(int((t_max - t_min).total_seconds() * 1e9), 1)
            attempts = 0
            made = 0
            src_lats = pool["lat"].to_numpy(dtype=float)
            src_lons = pool["lon"].to_numpy(dtype=float)
            while made < n_neg and attempts < n_neg * max_attempts_per_neg:
                attempts += 1
                j = int(rng.integers(0, len(pool)))
                lat = float(src_lats[j] + rng.normal(0, jitter_deg))
                lon = float(src_lons[j] + rng.normal(0, jitter_deg))
                offset = int(rng.integers(0, span_ns))
                utc_ts = t_min + pd.Timedelta(nanoseconds=offset)
                if index.collides(lat, lon, utc_ts):
                    continue
                local_ts = utc_ts.tz_convert("America/New_York")
                rows.append(
                    {
                        "crash_id": f"neg-{state}-{temporal}-{made}",
                        "state": state,
                        "lat": lat,
                        "lon": lon,
                        "utc_ts": utc_ts,
                        "local_ts": local_ts,
                        "crash_ts": utc_ts,
                        "severity": "O",
                        "animal_class": "none",
                        "label_all": 0,
                        "label_injury_plus": 0,
                        "is_negative": True,
                        "temporal_split": temporal,
                        "in_state_bbox": True,
                    }
                )
                made += 1
    if not rows:
        return positives.iloc[0:0].copy()
    return pd.DataFrame(rows)
