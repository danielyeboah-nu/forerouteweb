"""Temporal and spatial-block splits (CONTRACT §4 / ML-5)."""
from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd

from .config import (
    SPATIAL_BLOCK_DEG,
    SPATIAL_FOLDS,
    SPATIAL_HOLDOUT_FOLD,
    SPATIAL_SEED,
    TEST_YEAR,
    TRAIN_SAMPLE_END,
    TRAIN_SAMPLE_START,
)


def spatial_block_id(lat, lon, deg: float = SPATIAL_BLOCK_DEG) -> pd.Series:
    lat_s = lat if isinstance(lat, pd.Series) else pd.Series(np.asarray(lat, dtype=float))
    lon_s = lon if isinstance(lon, pd.Series) else pd.Series(np.asarray(lon, dtype=float), index=lat_s.index)
    inv = 1.0 / deg
    bi = np.floor(lat_s.to_numpy(dtype=float) * inv + 1e-9).astype(np.int64)
    bj = np.floor(lon_s.to_numpy(dtype=float) * inv + 1e-9).astype(np.int64)
    return pd.Series([f"{a}:{b}" for a, b in zip(bi, bj)], index=lat_s.index)


def _fold_for_block(block_id: str, n_folds: int, seed: int) -> int:
    # Fold is a function of geography only so a block never spans train and test
    # even across state borders (CONTRACT §4).
    raw = f"{seed}:{block_id}".encode()
    return int(hashlib.sha256(raw).hexdigest(), 16) % n_folds


def assign_spatial_folds(
    df: pd.DataFrame,
    *,
    n_folds: int = SPATIAL_FOLDS,
    seed: int = SPATIAL_SEED,
    deg: float = SPATIAL_BLOCK_DEG,
) -> pd.DataFrame:
    out = df.copy()
    out["spatial_block"] = spatial_block_id(out["lat"], out["lon"], deg)
    # Cache fold per block id for speed and consistency.
    folds = {b: _fold_for_block(b, n_folds, seed) for b in out["spatial_block"].unique()}
    out["spatial_fold"] = out["spatial_block"].map(folds)
    return out


def temporal_mask(local_ts: pd.Series, start: str, end: str) -> pd.Series:
    d = local_ts.dt.tz_localize(None) if getattr(local_ts.dt, "tz", None) else local_ts
    return (d >= pd.Timestamp(start)) & (d < pd.Timestamp(end) + pd.Timedelta(days=1))


def assign_splits(
    df: pd.DataFrame,
    *,
    train_start: str = TRAIN_SAMPLE_START,
    train_end: str = TRAIN_SAMPLE_END,
    test_year: int = TEST_YEAR,
    holdout_fold: int = SPATIAL_HOLDOUT_FOLD,
    n_folds: int = SPATIAL_FOLDS,
    seed: int = SPATIAL_SEED,
) -> pd.DataFrame:
    """Add split columns. Headline eval = temporal test ∩ spatial holdout."""
    out = assign_spatial_folds(df, n_folds=n_folds, seed=seed)
    local = out["local_ts"]
    is_train_years = temporal_mask(local, train_start, train_end)
    is_test_year = local.dt.year == test_year
    # 2021 history-only rows and 2026 forward-check stay out of train/test samples.
    out["temporal_split"] = np.where(
        is_train_years, "train", np.where(is_test_year, "test", "exclude")
    )
    out["spatial_holdout"] = out["spatial_fold"] == holdout_fold
    out["split"] = "exclude"
    train_ok = is_train_years & ~out["spatial_holdout"]
    test_ok = is_test_year & out["spatial_holdout"]
    out.loc[train_ok, "split"] = "train"
    out.loc[test_ok, "split"] = "test"
    # Also keep full temporal test (all blocks) and train-years holdout for reporting.
    out.loc[is_test_year & ~out["spatial_holdout"], "split"] = "test_in_block"
    out.loc[is_train_years & out["spatial_holdout"], "split"] = "train_holdout"
    return out


def leakage_report(df: pd.DataFrame) -> dict:
    """Automated checks: no shared spatial blocks between headline train and test."""
    train = df[df["split"] == "train"]
    test = df[df["split"] == "test"]
    train_blocks = set(train["spatial_block"])
    test_blocks = set(test["spatial_block"])
    shared = sorted(train_blocks & test_blocks)
    train_max = train["local_ts"].max() if len(train) else None
    test_min = test["local_ts"].min() if len(test) else None
    temporal_ok = True
    if train_max is not None and test_min is not None:
        temporal_ok = train_max < test_min or (
            train["local_ts"].dt.year.max() < test["local_ts"].dt.year.min()
        )
    return {
        "shared_spatial_blocks": shared,
        "n_shared_spatial_blocks": len(shared),
        "spatial_leakage": len(shared) > 0,
        "train_rows": int(len(train)),
        "test_rows": int(len(test)),
        "temporal_ok": bool(temporal_ok),
        "train_local_max": None if train_max is None else str(train_max),
        "test_local_min": None if test_min is None else str(test_min),
        "seed": SPATIAL_SEED,
        "holdout_fold": SPATIAL_HOLDOUT_FOLD,
    }
