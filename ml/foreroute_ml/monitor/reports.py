"""Regenerate the four Evidently HTML reports for New England (or Boston legacy)."""
from __future__ import annotations

import warnings
from pathlib import Path
from typing import Iterable

import pandas as pd
from sklearn.model_selection import train_test_split

from ..schema import WIRE_FEATURES
from .config import (
    ACTIVE_WIRE_FEATURES,
    CATEGORICAL_WIRE,
    NUMERIC_WIRE,
    OUTPUT_LABEL_COL,
    OUTPUT_PROBA_COL,
    PSI_THRESHOLD_DEFAULT,
    TARGET_COL,
)
from .trigger import evaluate_retrain_trigger, write_trigger_artifacts
from .windows import prepare_ne_windows, score_window


def _evidently_imports():
    from evidently import DataDefinition, Dataset, Report
    from evidently.core.datasets import BinaryClassification
    from evidently.presets import ClassificationPreset, DataDriftPreset, DataSummaryPreset

    return {
        "DataDefinition": DataDefinition,
        "Dataset": Dataset,
        "Report": Report,
        "BinaryClassification": BinaryClassification,
        "ClassificationPreset": ClassificationPreset,
        "DataDriftPreset": DataDriftPreset,
        "DataSummaryPreset": DataSummaryPreset,
    }


def make_drift_dataset(df: pd.DataFrame, *, numeric: Iterable[str], categorical: Iterable[str]):
    ev = _evidently_imports()
    definition = ev["DataDefinition"](
        numerical_columns=[c for c in numeric if c in df.columns],
        categorical_columns=[c for c in categorical if c in df.columns],
    )
    return ev["Dataset"].from_pandas(df, data_definition=definition)


def make_classification_dataset(df: pd.DataFrame, *, numeric: Iterable[str], categorical: Iterable[str]):
    ev = _evidently_imports()
    classification = None
    if TARGET_COL in df.columns:
        classification = [
            ev["BinaryClassification"](
                target=TARGET_COL,
                prediction_labels=OUTPUT_LABEL_COL,
                prediction_probas=OUTPUT_PROBA_COL,
                pos_label=1,
            )
        ]
    definition = ev["DataDefinition"](
        numerical_columns=[c for c in numeric if c in df.columns],
        categorical_columns=[c for c in categorical if c in df.columns],
        classification=classification,
    )
    return ev["Dataset"].from_pandas(df, data_definition=definition)


def _save(report, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    report.save_html(str(path))
    return path


def write_evidently_reports(
    reference: pd.DataFrame,
    current: pd.DataFrame,
    out_dir: str | Path,
    *,
    feature_cols: tuple[str, ...] | list[str] = WIRE_FEATURES,
    numeric: tuple[str, ...] | list[str] = NUMERIC_WIRE,
    categorical: tuple[str, ...] | list[str] = CATEGORICAL_WIRE,
    drift_columns: tuple[str, ...] | list[str] | None = None,
) -> dict[str, Path]:
    """Write the four standard Evidently HTML reports.

    Data-quality covers all ``feature_cols`` (full 15-column wire).
    Data-drift defaults to active features only when ``drift_columns`` is None.
    """
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        ev = _evidently_imports()
        out_dir = Path(out_dir)
        drift_cols = list(drift_columns) if drift_columns is not None else list(ACTIVE_WIRE_FEATURES)
        quality_cols = list(feature_cols)

        paths: dict[str, Path] = {}

        r1 = ev["Report"]([ev["DataDriftPreset"](columns=drift_cols)])
        snap1 = r1.run(
            reference_data=make_drift_dataset(reference[drift_cols], numeric=numeric, categorical=categorical),
            current_data=make_drift_dataset(current[drift_cols], numeric=numeric, categorical=categorical),
        )
        paths["01_data_drift.html"] = _save(snap1, out_dir / "01_data_drift.html")

        r2 = ev["Report"]([ev["DataSummaryPreset"]()])
        snap2 = r2.run(
            reference_data=make_drift_dataset(reference[quality_cols], numeric=numeric, categorical=categorical),
            current_data=make_drift_dataset(current[quality_cols], numeric=numeric, categorical=categorical),
        )
        paths["02_data_quality.html"] = _save(snap2, out_dir / "02_data_quality.html")

        out_def = ev["DataDefinition"](numerical_columns=[OUTPUT_PROBA_COL])
        out_ref = ev["Dataset"].from_pandas(reference[[OUTPUT_PROBA_COL]], data_definition=out_def)
        out_cur = ev["Dataset"].from_pandas(current[[OUTPUT_PROBA_COL]], data_definition=out_def)
        r3 = ev["Report"]([ev["DataDriftPreset"](columns=[OUTPUT_PROBA_COL])])
        snap3 = r3.run(reference_data=out_ref, current_data=out_cur)
        paths["03_output_drift.html"] = _save(snap3, out_dir / "03_output_drift.html")

        if TARGET_COL in reference.columns and TARGET_COL in current.columns:
            r4 = ev["Report"]([ev["ClassificationPreset"]()])
            snap4 = r4.run(
                reference_data=make_classification_dataset(reference, numeric=numeric, categorical=categorical),
                current_data=make_classification_dataset(current, numeric=numeric, categorical=categorical),
            )
            paths["04_classification_performance.html"] = _save(
                snap4, out_dir / "04_classification_performance.html"
            )

        legacy = out_dir / "05_regression_performance.html"
        if legacy.exists():
            legacy.unlink()

        return paths


def run_ne_monitoring(
    *,
    sample: bool = False,
    dataset: str | Path | None = None,
    model_path: str | Path | None = None,
    out_dir: str | Path,
    psi_threshold: float = PSI_THRESHOLD_DEFAULT,
    current_split: str = "test",
    label_col: str = "label_all",
    seed: int = 42,
    write_reports: bool = True,
    write_trigger: bool = True,
) -> dict:
    """End-to-end NE monitoring: score windows, PSI trigger, optional Evidently HTML."""
    prepared = prepare_ne_windows(
        sample=sample,
        dataset=dataset,
        model_path=model_path,
        current_split=current_split,
        label_col=label_col,
        seed=seed,
    )
    reference = prepared["reference"]
    current = prepared["current"]
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    decision = evaluate_retrain_trigger(reference, current, psi_threshold=psi_threshold)
    artifacts: dict = {"decision": decision, "origin": prepared["origin"]}
    if write_trigger:
        artifacts["trigger_paths"] = write_trigger_artifacts(decision, out_dir)
    if write_reports:
        artifacts["report_paths"] = write_evidently_reports(reference, current, out_dir)
    return artifacts


def run_boston_legacy(
    *,
    data_path: str | Path,
    model,
    out_dir: str | Path,
    feature_cols: list[str] | tuple[str, ...] = WIRE_FEATURES,
    threshold: float = 0.35,
    random_state: int = 42,
) -> dict:
    """Preserve the pre-FR-8 Boston stratified-split monitoring entrypoint."""
    df = pd.read_csv(data_path)
    cols = list(feature_cols)
    X = df[cols]
    y = df["label"].astype(int)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=random_state, stratify=y
    )
    ref = X_train.copy()
    ref["label"] = y_train.values
    cur = X_test.copy()
    cur["label"] = y_test.values
    # Attach a temporary label_all so score_window can normalize to TARGET_COL.
    ref["label_all"] = ref["label"]
    cur["label_all"] = cur["label"]
    reference = score_window(ref, model, label_col="label_all", threshold=threshold)
    current = score_window(cur, model, label_col="label_all", threshold=threshold)
    paths = write_evidently_reports(
        reference,
        current,
        out_dir,
        feature_cols=cols,
        drift_columns=cols,  # Boston-era: drift all 15 inputs
    )
    return {"report_paths": paths, "reference": reference, "current": current}
