"""Post-hoc calibration fit on one split. Callers must pass train_holdout only."""
from __future__ import annotations

import numpy as np
from sklearn.base import BaseEstimator
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score


class IdentityCalibrator(BaseEstimator):
    method = "none"

    def fit(self, raw, y):
        return self

    def transform(self, raw):
        return np.clip(np.asarray(raw, dtype=float).ravel(), 0.0, 1.0)


class ProbabilityCalibrator(BaseEstimator):
    def __init__(self, method: str = "isotonic"):
        self.method = method

    def fit(self, raw, y):
        raw = np.asarray(raw, dtype=float).ravel()
        y = np.asarray(y).ravel().astype(int)
        if self.method == "isotonic":
            self.model_ = IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0)
            self.model_.fit(raw, y)
        elif self.method == "sigmoid":
            self.model_ = LogisticRegression(solver="lbfgs", max_iter=200)
            self.model_.fit(raw.reshape(-1, 1), y)
            coef = float(self.model_.coef_.ravel()[0])
            # A negative slope would reverse risk order. Refuse it.
            if coef <= 0:
                raise ValueError("sigmoid calibrator is not monotone increasing")
            self.coef_ = coef
        else:
            raise ValueError(f"unknown calibrator {self.method}")
        return self

    def transform(self, raw):
        raw = np.asarray(raw, dtype=float).ravel()
        if self.method == "isotonic":
            return np.clip(self.model_.predict(raw), 0.0, 1.0)
        return self.model_.predict_proba(raw.reshape(-1, 1))[:, 1]


class CalibratedModel(BaseEstimator):
    """Pre-fit base pipeline plus a pre-fit calibrator. ``predict_proba`` is calibrated."""

    def __init__(self, base, calibrator, method: str = "none"):
        self.base = base
        self.calibrator = calibrator
        self.method = method

    def fit(self, X, y=None):
        return self

    def predict_proba(self, X):
        raw = self.base.predict_proba(X)[:, 1]
        p = np.clip(np.asarray(self.calibrator.transform(raw), dtype=float), 0.0, 1.0)
        return np.column_stack([1.0 - p, p])

    def predict(self, X):
        return (self.predict_proba(X)[:, 1] >= 0.5).astype(int)


def _safe_roc(y, p):
    y = np.asarray(y).astype(int)
    if len(np.unique(y)) < 2:
        return None
    return float(roc_auc_score(y, p))


def select_calibrator(raw, y, *, roc_drop_limit: float = 0.02) -> tuple[object, str, dict]:
    """Pick identity, isotonic, or sigmoid by holdout Brier. Never sees the test split."""
    raw = np.asarray(raw, dtype=float).ravel()
    y = np.asarray(y).astype(int).ravel()
    raw_brier = float(brier_score_loss(y, np.clip(raw, 0, 1)))
    raw_roc = _safe_roc(y, raw)
    candidates = [("none", IdentityCalibrator().fit(raw, y), raw_brier, raw_roc)]
    notes = []
    for method in ("isotonic", "sigmoid"):
        try:
            cal = ProbabilityCalibrator(method).fit(raw, y)
        except ValueError as exc:
            notes.append(f"{method}: {exc}")
            continue
        pred = cal.transform(raw)
        roc = _safe_roc(y, pred)
        if raw_roc is not None and roc is not None and roc < raw_roc - roc_drop_limit:
            notes.append(f"{method}: roc {roc:.4f} dropped more than {roc_drop_limit} from {raw_roc:.4f}")
            continue
        candidates.append((method, cal, float(brier_score_loss(y, pred)), roc))
    method, cal, brier, roc = min(candidates, key=lambda item: item[2])
    report = {
        "selected": method,
        "holdout_brier": brier,
        "holdout_roc_auc": roc,
        "uncalibrated_brier": raw_brier,
        "uncalibrated_roc_auc": raw_roc,
        "rejected": notes,
        "fit_split": "train_holdout",
    }
    return cal, method, report
