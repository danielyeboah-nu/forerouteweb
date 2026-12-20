"""Leakage-safe prior_year_crash_count (CONTRACT §3.4, cell-based)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import CRASH_CELL_DEG, CRASH_CELL_RADIUS, HISTORY_DAYS, REPORTING_LAG_DAYS


def cell_indices(lat: np.ndarray | pd.Series, lon: np.ndarray | pd.Series, deg: float = CRASH_CELL_DEG):
    # Multiply then floor to avoid float-division edge cases (e.g. 42.30 / 0.05).
    inv = 1.0 / deg
    lat_a = np.asarray(lat, dtype=float)
    lon_a = np.asarray(lon, dtype=float)
    return np.floor(lat_a * inv + 1e-9).astype(np.int64), np.floor(lon_a * inv + 1e-9).astype(np.int64)


def _window_bounds(sample_utc: pd.Series, lag_days: int = REPORTING_LAG_DAYS, history_days: int = HISTORY_DAYS):
    t = pd.to_datetime(sample_utc, utc=True)
    end = t - pd.Timedelta(days=lag_days)
    start = end - pd.Timedelta(days=history_days)
    return start, end


def build_crash_index(
    crashes: pd.DataFrame,
    *,
    lat_col: str = "lat",
    lon_col: str = "lon",
    ts_col: str = "utc_ts",
    deg: float = CRASH_CELL_DEG,
) -> dict[tuple[int, int], np.ndarray]:
    """Map (cell_lat_i, cell_lon_i) → sorted utc_ts as int64 ns."""
    lat_i, lon_i = cell_indices(crashes[lat_col], crashes[lon_col], deg)
    ts = pd.to_datetime(crashes[ts_col], utc=True).astype("int64").to_numpy()
    buckets: dict[tuple[int, int], list[int]] = {}
    for la, lo, t in zip(lat_i, lon_i, ts):
        if np.isnan(la) or np.isnan(lo):
            continue
        key = (int(la), int(lo))
        buckets.setdefault(key, []).append(int(t))
    return {k: np.sort(np.asarray(v, dtype=np.int64)) for k, v in buckets.items()}


def _count_in_window(sorted_ts: np.ndarray, start_ns: int, end_ns: int) -> int:
    """Count timestamps in [start_ns, end_ns)."""
    if sorted_ts.size == 0:
        return 0
    left = np.searchsorted(sorted_ts, start_ns, side="left")
    right = np.searchsorted(sorted_ts, end_ns, side="left")
    return int(right - left)


def prior_year_crash_count(
    samples: pd.DataFrame,
    crashes: pd.DataFrame | dict[tuple[int, int], np.ndarray],
    *,
    lat_col: str = "lat",
    lon_col: str = "lon",
    ts_col: str = "utc_ts",
    lag_days: int = REPORTING_LAG_DAYS,
    history_days: int = HISTORY_DAYS,
    deg: float = CRASH_CELL_DEG,
    radius: int = CRASH_CELL_RADIUS,
) -> np.ndarray:
    """Count crashes in the 3×3 cell neighborhood with utc_ts in [t−L−365d, t−L).

    The upper bound is exclusive of t−L, so a sample never sees crashes at or
    after its own event (zero temporal leakage into the feature window).
    """
    index = crashes if isinstance(crashes, dict) else build_crash_index(
        crashes, lat_col=lat_col, lon_col=lon_col, ts_col=ts_col, deg=deg
    )
    start, end = _window_bounds(samples[ts_col], lag_days=lag_days, history_days=history_days)
    start_ns = start.astype("int64").to_numpy()
    end_ns = end.astype("int64").to_numpy()
    lat_i, lon_i = cell_indices(samples[lat_col], samples[lon_col], deg)
    counts = np.zeros(len(samples), dtype=np.int32)
    for i in range(len(samples)):
        total = 0
        la, lo = int(lat_i[i]), int(lon_i[i])
        for dlat in range(-radius, radius + 1):
            for dlon in range(-radius, radius + 1):
                bucket = index.get((la + dlat, lo + dlon))
                if bucket is None:
                    continue
                total += _count_in_window(bucket, int(start_ns[i]), int(end_ns[i]))
        counts[i] = total
    return counts


def assert_no_temporal_leakage(
    samples: pd.DataFrame,
    crashes: pd.DataFrame,
    counts: np.ndarray | None = None,
    *,
    lag_days: int = REPORTING_LAG_DAYS,
    history_days: int = HISTORY_DAYS,
) -> None:
    """Raise if a sample's count includes any crash at or after t−L.

    Checks (per sample with a positive count):
    1. Brute-force recount over the legal window [t−L−365d, t−L) matches `counts`.
    2. When crashes exist in the reporting-lag gap [t−L, t), a leaky [start, t)
       window would be strictly larger than the legal count — so the feature
       must have excluded those gap crashes.
    """
    if counts is None:
        counts = prior_year_crash_count(samples, crashes, lag_days=lag_days, history_days=history_days)
    start, end = _window_bounds(samples["utc_ts"], lag_days=lag_days, history_days=history_days)
    crash_ts = pd.to_datetime(crashes["utc_ts"], utc=True)
    sample_ts = pd.to_datetime(samples["utc_ts"], utc=True)
    sample_lat_i, sample_lon_i = cell_indices(samples["lat"], samples["lon"])
    crash_lat_i, crash_lon_i = cell_indices(crashes["lat"], crashes["lon"])
    for i in range(len(samples)):
        la, lo = int(sample_lat_i[i]), int(sample_lon_i[i])
        near = (
            (np.abs(crash_lat_i - la) <= CRASH_CELL_RADIUS)
            & (np.abs(crash_lon_i - lo) <= CRASH_CELL_RADIUS)
        )
        in_window = (crash_ts >= start.iloc[i]) & (crash_ts < end.iloc[i])
        brute = int((near & in_window).sum())
        if brute != int(counts[i]):
            raise AssertionError(f"sample {i}: count {counts[i]} != brute {brute}")

        lag_gap = near & (crash_ts >= end.iloc[i]) & (crash_ts < sample_ts.iloc[i])
        n_gap = int(lag_gap.sum())
        if n_gap == 0:
            continue
        # A window that forgot the reporting lag would count [start, t).
        leaky = int((near & (crash_ts >= start.iloc[i]) & (crash_ts < sample_ts.iloc[i])).sum())
        if leaky != brute + n_gap:
            raise AssertionError(
                f"sample {i}: lag-gap accounting inconsistent "
                f"(leaky={leaky}, brute={brute}, n_gap={n_gap})"
            )
        if int(counts[i]) >= leaky:
            raise AssertionError(
                f"sample {i}: count {counts[i]} did not exclude {n_gap} "
                f"crash(es) in the reporting-lag gap [t-L, t)"
            )
