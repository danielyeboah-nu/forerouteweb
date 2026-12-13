"""Candidate estimators. CatBoost is included only when the package imports."""
from __future__ import annotations

import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .features import DerivedFeatureTransformer


def available_model_names() -> list[str]:
    names = ["logreg", "lightgbm", "xgboost", "histgb"]
    try:
        import catboost  # noqa: F401
    except ImportError:
        return names
    names.append("catboost")
    return names


def make_estimator(name: str, y, *, seed: int, n_estimators: int):
    y_arr = np.asarray(y).astype(int)
    pos = max(1, int((y_arr == 1).sum()))
    neg = max(1, int((y_arr == 0).sum()))
    scale_pos = float(neg / pos)
    if name == "logreg":
        return LogisticRegression(
            C=1.0,
            max_iter=400,
            class_weight="balanced",
            random_state=seed,
            solver="lbfgs",
        )
    if name == "lightgbm":
        from lightgbm import LGBMClassifier

        return LGBMClassifier(
            n_estimators=n_estimators,
            learning_rate=0.08,
            num_leaves=16,
            min_child_samples=8,
            subsample=0.9,
            colsample_bytree=0.9,
            scale_pos_weight=scale_pos,
            random_state=seed,
            n_jobs=1,
            verbose=-1,
            deterministic=True,
            force_col_wise=True,
        )
    if name == "xgboost":
        from xgboost import XGBClassifier

        return XGBClassifier(
            n_estimators=n_estimators,
            max_depth=3,
            learning_rate=0.08,
            subsample=0.9,
            colsample_bytree=0.9,
            scale_pos_weight=scale_pos,
            random_state=seed,
            n_jobs=1,
            verbosity=0,
            objective="binary:logistic",
            eval_metric="logloss",
        )
    if name == "histgb":
        from sklearn.ensemble import HistGradientBoostingClassifier

        return HistGradientBoostingClassifier(
            max_iter=n_estimators,
            max_depth=3,
            learning_rate=0.08,
            min_samples_leaf=8,
            class_weight="balanced",
            random_state=seed,
        )
    if name == "catboost":
        from catboost import CatBoostClassifier

        return CatBoostClassifier(
            iterations=n_estimators,
            depth=4,
            learning_rate=0.08,
            loss_function="Logloss",
            auto_class_weights="Balanced",
            random_seed=seed,
            verbose=False,
            allow_writing_files=False,
        )
    raise ValueError(f"unknown model {name!r}")


def make_pipeline(estimator, *, variant: dict, scale_numeric: bool = False) -> Pipeline:
    derived = DerivedFeatureTransformer(**variant)
    num_steps = [("imputer", SimpleImputer(strategy="median"))]
    if scale_numeric:
        num_steps.append(("scale", StandardScaler()))
    pre = ColumnTransformer(
        [
            ("num", Pipeline(num_steps), derived.numeric_columns()),
            (
                "cat",
                Pipeline(
                    [
                        ("imputer", SimpleImputer(strategy="most_frequent")),
                        ("oh", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
                    ]
                ),
                derived.categorical_columns(),
            ),
        ],
        remainder="drop",
    )
    return Pipeline([("derived", derived), ("pre", pre), ("clf", estimator)])


def is_tree_model(name: str) -> bool:
    return name in {"lightgbm", "xgboost", "histgb", "catboost"}
