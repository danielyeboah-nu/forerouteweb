"""Build reference / current scored windows for NE drift monitoring."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from ..schema import WIRE_FEATURES
from ..train.calibrate import CalibratedModel, select_calibrator
from ..train.features import ABLATION_VARIANTS
from ..train.models import make_estimator, make_pipeline
from ..train.synthetic import make_synthetic_frame
from .config import (
    CLASSIFICATION_THRESHOLD,
    CURRENT_SPLIT_DEFAULT,
    OUTPUT_LABEL_COL,
    OUTPUT_PROBA_COL,
    REFERENCE_SPLIT,
    TARGET_COL,
)


def _predict_proba(model, X: pd.DataFrame) -> np.ndarray:
    if hasattr(model, "predict_proba"):
        proba = model.predict_proba(X)
        arr = np.asarray(proba)
        if arr.ndim == 2 and arr.shape[1] >= 2:
            return arr[:, 1].astype(float)
        return arr.ravel().astype(float)
    # MLflow pyfunc / NERiskPyfunc return a 1-d probability vector.
    pred = np.asarray(model.predict(X), dtype=float).ravel()
    return pred


def score_window(
    frame: pd.DataFrame,
    model,
    *,
    label_col: str | None = "label_all",
    threshold: float = CLASSIFICATION_THRESHOLD,
) -> pd.DataFrame:
    missing = [c for c in WIRE_FEATURES if c not in frame.columns]
    if missing:
        raise ValueError(f"window missing wire columns {missing}")
    out = frame.copy()
    X = out.loc[:, list(WIRE_FEATURES)]
    proba = _predict_proba(model, X)
    out[OUTPUT_PROBA_COL] = proba
    out[OUTPUT_LABEL_COL] = (proba >= threshold).astype(int)
    if label_col and label_col in out.columns:
        out[TARGET_COL] = out[label_col].astype(int)
    elif "label" in out.columns:
        out[TARGET_COL] = out["label"].astype(int)
    return out


def load_model(path: str | Path):
    path = Path(path)
    if path.is_dir():
        import mlflow.pyfunc

        return mlflow.pyfunc.load_model(str(path))
    return joblib.load(path)


def fit_sample_model(frame: pd.DataFrame, *, seed: int = 42, n_estimators: int = 40, label_col: str = "label_all"):
    """Tiny deterministic LightGBM + isotonic calibrator for --sample runs."""
    train = frame.loc[frame["split"] == REFERENCE_SPLIT]
    hold = frame.loc[frame["split"] == "train_holdout"]
    if len(hold) == 0:
        hold = train
    X_train = train.loc[:, list(WIRE_FEATURES)]
    y_train = train[label_col].astype(int).to_numpy()
    X_hold = hold.loc[:, list(WIRE_FEATURES)]
    y_hold = hold[label_col].astype(int).to_numpy()
    variant = ABLATION_VARIANTS["full_with_lat_lon"]
    estimator = make_estimator("lightgbm", y_train, seed=seed, n_estimators=n_estimators)
    pipe = make_pipeline(estimator, variant=variant)
    pipe.fit(X_train, y_train)
    raw = pipe.predict_proba(X_hold)[:, 1]
    calibrator, method, _ = select_calibrator(raw, y_hold)
    return CalibratedModel(pipe, calibrator, method=method)


def load_dataset(path: str | Path) -> pd.DataFrame:
    path = Path(path)
    if path.suffix == ".parquet":
        return pd.read_parquet(path)
    return pd.read_csv(path)


def split_windows(
    frame: pd.DataFrame,
    *,
    reference_split: str = REFERENCE_SPLIT,
    current_split: str = CURRENT_SPLIT_DEFAULT,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    if "split" not in frame.columns:
        raise ValueError("dataset needs a split column (train / test / …)")
    ref = frame.loc[frame["split"] == reference_split].copy()
    cur = frame.loc[frame["split"] == current_split].copy()
    if len(ref) == 0:
        raise ValueError(f"no rows for reference split {reference_split!r}")
    if len(cur) == 0:
        raise ValueError(f"no rows for current split {current_split!r}")
    return ref, cur


def prepare_ne_windows(
    *,
    sample: bool = False,
    dataset: str | Path | None = None,
    model_path: str | Path | None = None,
    current_split: str = CURRENT_SPLIT_DEFAULT,
    label_col: str = "label_all",
    seed: int = 42,
    n_estimators: int = 40,
    threshold: float = CLASSIFICATION_THRESHOLD,
) -> dict[str, Any]:
    """Return scored reference/current frames plus the model used."""
    if sample:
        frame = make_synthetic_frame(seed=seed)
        model = fit_sample_model(frame, seed=seed, n_estimators=n_estimators, label_col=label_col)
        origin = "synthetic_fixture"
    else:
        if dataset is None:
            raise ValueError("pass dataset=… or sample=True")
        frame = load_dataset(dataset)
        if model_path is None:
            raise ValueError("full NE runs need model_path=… (joblib or MLflow dir)")
        model = load_model(model_path)
        origin = str(dataset)

    ref_raw, cur_raw = split_windows(frame, current_split=current_split)
    reference = score_window(ref_raw, model, label_col=label_col, threshold=threshold)
    current = score_window(cur_raw, model, label_col=label_col, threshold=threshold)
    return {
        "reference": reference,
        "current": current,
        "model": model,
        "frame": frame,
        "origin": origin,
        "label_col": label_col,
        "threshold": threshold,
    }
