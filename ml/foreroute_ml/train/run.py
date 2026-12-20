"""FR-7 training, calibration, ablation, and the four SHAP gates."""
from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from ..config import GENERATED_DIR
from ..schema import WIRE_FEATURES
from .calibrate import CalibratedModel, select_calibrator
from .features import ABLATION_VARIANTS
from .gates import (
    border_discontinuity,
    gate_global,
    gate_parity,
    gate_stability,
    geo_shap_sum,
    lat_lon_guardrail,
    stratified_shap_sample,
    tree_shap_matrix,
)
from .metrics import binary_metrics, slice_metrics
from .models import available_model_names, is_tree_model, make_estimator, make_pipeline
from .reports import FULL_SCALE_COMMANDS, SAMPLE_COMMAND, benchmark_markdown, gates_markdown, jsonable
from .synthetic import make_synthetic_frame

BOSTON_QUOTED_ROC_AUC = 0.6506
BOSTON_BBOX = {"lat": (42.20, 42.45), "lon": (-71.20, -70.95)}


def _write(path: Path, payload) -> None:
    path.write_text(json.dumps(jsonable(payload), indent=2) + "\n")


def _splits(frame: pd.DataFrame) -> dict[str, pd.DataFrame]:
    if "split" not in frame.columns:
        raise ValueError("frame needs a split column (train, train_holdout, test, test_in_block)")
    return {name: frame.loc[frame["split"] == name].copy() for name in ("train", "train_holdout", "test", "test_in_block")}


def _xy(frame: pd.DataFrame, label_col: str):
    missing = [c for c in WIRE_FEATURES if c not in frame.columns]
    if missing:
        raise ValueError(f"dataset missing wire columns {missing}")
    if label_col not in frame.columns:
        raise ValueError(f"label column {label_col!r} not in dataset")
    return frame.loc[:, list(WIRE_FEATURES)].copy(), frame[label_col].astype(int).to_numpy()


def _fit_pipe(name: str, variant_name: str, X, y, *, seed: int, n_estimators: int):
    variant = ABLATION_VARIANTS[variant_name]
    estimator = make_estimator(name, y, seed=seed, n_estimators=n_estimators)
    pipe = make_pipeline(estimator, variant=variant, scale_numeric=(name == "logreg"))
    pipe.fit(X, y)
    return pipe


def _calibrate(pipe, X_hold, y_hold):
    raw = pipe.predict_proba(X_hold)[:, 1]
    calibrator, method, report = select_calibrator(raw, y_hold)
    wrapped = CalibratedModel(pipe, calibrator, method=method)
    return wrapped, report


def _score_model(model, parts, label_col: str) -> dict:
    scored = {}
    for name, frame in parts.items():
        if len(frame) == 0:
            continue
        X, y = _xy(frame, label_col)
        scored[name] = slice_metrics(frame, y, model.predict_proba(X)[:, 1])
    return scored


def _overall(scored: dict, split: str) -> dict:
    block = scored.get(split) or {}
    return block.get("overall") or {}


def boston_baseline_note(repo_ml: Path, eval_frame: pd.DataFrame | None) -> dict:
    csv_path = repo_ml / "data" / "boston_crash_dataset.csv"
    note = {
        "dataset_present": csv_path.exists(),
        "model_artifact_present": False,
        "quoted_random_split_roc_auc": BOSTON_QUOTED_ROC_AUC,
        "caveat": (
            "0.6506 is the published ForeRoute-BostonRisk ROC-AUC on a random split. "
            "It is not a spatial-block measurement and is not recomputed here."
        ),
        "rescored": False,
        "ne_model_on_boston_bbox": None,
    }
    if csv_path.exists():
        # Row count only. The legacy model artifact is not in this checkout.
        with csv_path.open() as handle:
            note["dataset_rows"] = max(0, sum(1 for _ in handle) - 1)
    if eval_frame is not None and {"lat", "lon"}.issubset(eval_frame.columns):
        lat = pd.to_numeric(eval_frame["lat"], errors="coerce")
        lon = pd.to_numeric(eval_frame["lon"], errors="coerce")
        mask = lat.between(*BOSTON_BBOX["lat"]) & lon.between(*BOSTON_BBOX["lon"])
        note["eval_rows_in_boston_bbox"] = int(mask.sum())
    return note


def run_experiment(
    frame: pd.DataFrame,
    out_dir: str | Path,
    *,
    sample: bool = False,
    seed: int = 42,
    models: tuple[str, ...] | None = None,
    label_col: str = "label_all",
    n_estimators: int | None = None,
    save_mlflow: bool = False,
    interactions: bool = False,
    data_origin: str = "dataset_file",
    shap_rows: int = 2000,
) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    parts = _splits(frame)
    for required in ("train", "train_holdout", "test"):
        if len(parts[required]) == 0:
            raise ValueError(f"split {required!r} is empty")
    if parts["train"]["split"].isin(["test", "train_holdout"]).any():
        raise AssertionError("train split overlaps calibration or test")
    n_est = n_estimators if n_estimators is not None else (40 if sample else 300)
    names = list(models) if models is not None else available_model_names()
    unknown = [name for name in names if name not in available_model_names() and name != "catboost"]
    if unknown:
        raise ValueError(f"unknown models {unknown}")

    X_train, y_train = _xy(parts["train"], label_col)
    X_hold, y_hold = _xy(parts["train_holdout"], label_col)
    X_test_raw, y_test_raw = _xy(parts["test"], label_col)
    if len(np.unique(y_hold)) < 2:
        raise ValueError("train_holdout has a single class; cannot calibrate")

    fitted = {}
    model_reports = {}
    for name in names:
        pipe = _fit_pipe(name, "full_with_lat_lon", X_train, y_train, seed=seed, n_estimators=n_est)
        raw_hold = binary_metrics(y_hold, pipe.predict_proba(X_hold)[:, 1])
        raw_test = binary_metrics(y_test_raw, pipe.predict_proba(X_test_raw)[:, 1])
        calibrated, cal_report = _calibrate(pipe, X_hold, y_hold)
        scored = _score_model(calibrated, parts, label_col)
        fitted[name] = {"pipe": pipe, "calibrated": calibrated, "calibration": cal_report}
        model_reports[name] = {
            "family": name,
            "tree": is_tree_model(name),
            "calibration": cal_report,
            "selection_holdout_uncalibrated": raw_hold,
            "test_uncalibrated": raw_test,
            "splits": {split: block["overall"] for split, block in scored.items()},
            "slices": {split: {k: v for k, v in block.items() if k != "overall"} for split, block in scored.items()},
        }

    def _holdout_pr(name: str) -> float:
        value = model_reports[name]["selection_holdout_uncalibrated"].get("pr_auc")
        return -1.0 if value is None else float(value)

    winner = max(names, key=_holdout_pr)

    ablation = {}
    ablation_pipes = {}
    for variant_name in (
        "base_15",
        "plus_derived_physics",
        "plus_derived_time",
        "plus_log_history",
        "minus_lat_lon",
        "full_with_lat_lon",
        "full_without_lat_lon",
    ):
        if variant_name == "full_with_lat_lon" and "lightgbm" in fitted:
            pipe = fitted["lightgbm"]["pipe"]
        else:
            pipe = _fit_pipe("lightgbm", variant_name, X_train, y_train, seed=seed, n_estimators=n_est)
        ablation_pipes[variant_name] = pipe
        scored = {}
        for split in ("test", "test_in_block"):
            frame_s = parts[split]
            if len(frame_s) == 0:
                continue
            X_s, y_s = _xy(frame_s, label_col)
            scored[split] = binary_metrics(y_s, pipe.predict_proba(X_s)[:, 1])
        ablation[variant_name] = {"model": "lightgbm", "calibrated": False, "splits": scored}

    X_test, y_test = _xy(parts["test"], label_col)
    with_test = ablation["full_with_lat_lon"]["splits"]["test"]
    without_test = ablation["full_without_lat_lon"]["splits"]["test"]
    per_state = {}
    p_with = ablation_pipes["full_with_lat_lon"].predict_proba(X_test)[:, 1]
    p_without = ablation_pipes["full_without_lat_lon"].predict_proba(X_test)[:, 1]
    states = parts["test"]["state"].astype(str).to_numpy() if "state" in parts["test"].columns else np.array(["NA"] * len(parts["test"]))
    for state in sorted(set(states)):
        mask = states == state
        per_state[state] = {
            "with_lat_lon": binary_metrics(y_test[mask], p_with[mask]),
            "without_lat_lon": binary_metrics(y_test[mask], p_without[mask]),
        }

    shipped_name = winner
    shipped = fitted[winner]["calibrated"]
    lat_lon_action = "keep_lat_lon"
    # Guardrail uses LightGBM on the unseen-block test split. SHAP border term is filled after TreeSHAP.
    guardrail_partial = {
        "with_lat_lon_test": with_test,
        "without_lat_lon_test": without_test,
        "per_state_test": per_state,
    }

    tree_names = [name for name in names if is_tree_model(name)]
    if tree_names:
        # Gates explain the best tree on train_holdout, even if logistic regression wins the score.
        explained_name = max(tree_names, key=_holdout_pr)
        explained_pipe = fitted[explained_name]["pipe"]
    else:
        explained_name = "lightgbm"
        explained_pipe = ablation_pipes["full_with_lat_lon"]

    shap_input, shap_strata = stratified_shap_sample(
        parts["test"], explained_pipe.named_steps["derived"], n_random=shap_rows, seed=seed
    )
    shap_frame, shap_names, shap_matrix, shap_values = tree_shap_matrix(explained_pipe, shap_input, max_rows=None, seed=seed)
    gate1 = gate_global(shap_names, shap_matrix, shap_values, uniform=shap_frame["_shap_uniform"].to_numpy())
    border = {"score": None, "n_border_points": 0, "pairs": []}
    if "lat" in shap_frame.columns and "state" in shap_frame.columns:
        border = border_discontinuity(
            shap_frame["lat"],
            shap_frame["lon"],
            shap_frame["state"],
            geo_shap_sum(shap_names, shap_values),
        )
    guardrail = lat_lon_guardrail(with_test, without_test, border)
    guardrail["per_state_test"] = per_state
    lat_lon_action = guardrail["action"]

    if lat_lon_action == "drop_lat_lon":
        pipe = _fit_pipe(winner, "full_without_lat_lon", X_train, y_train, seed=seed, n_estimators=n_est)
        shipped, cal_report = _calibrate(pipe, X_hold, y_hold)
        shipped_name = f"{winner}_without_lat_lon"
        model_reports[shipped_name] = {
            "family": winner,
            "tree": is_tree_model(winner),
            "calibration": cal_report,
            "splits": {
                split: block["overall"]
                for split, block in _score_model(shipped, parts, label_col).items()
            },
            "guardrail_override": True,
        }
        if is_tree_model(winner):
            explained_name = shipped_name
            explained_pipe = pipe
            shap_frame, shap_names, shap_matrix, shap_values = tree_shap_matrix(explained_pipe, shap_input, max_rows=None, seed=seed)
            gate1 = gate_global(shap_names, shap_matrix, shap_values, uniform=shap_frame["_shap_uniform"].to_numpy())

    model_path = out_dir / "model.joblib"
    joblib.dump(shipped, model_path)
    loaded = joblib.load(model_path)
    wire_test = parts["test"].loc[:, list(WIRE_FEATURES)]
    gate4 = gate_parity(shipped, loaded, wire_test, shap_names, shap_values)
    gate3 = gate_stability(shap_frame, shap_names, shap_values)
    gate2 = dict(guardrail)
    gate2["passed"] = bool(guardrail["passed"])

    interactions_report = {"computed": False}
    if interactions:
        interactions_report = _interaction_note(explained_pipe, parts["test"], seed=seed)

    mlflow_dir = None
    mlflow_error = None
    if save_mlflow:
        mlflow_dir, mlflow_error = _save_mlflow(shipped, parts["test"], out_dir / "mlflow_model")

    benchmark = {
        "data_origin": data_origin,
        "synthetic": data_origin == "synthetic_fixture",
        "label_col": label_col,
        "seed": seed,
        "n_estimators": n_est,
        "rows": {name: int(len(part)) for name, part in parts.items()},
        "selection_split": "train_holdout",
        "selection_metric": "pr_auc_uncalibrated",
        "selected_family": winner,
        "shipped_model": shipped_name,
        "shipped_calibration": shipped.method,
        "lat_lon_action": lat_lon_action,
        "models": model_reports,
        "ablation": ablation,
        "boston_baseline": boston_baseline_note(Path(__file__).resolve().parents[2], parts["test"]),
        "commands": {"sample": SAMPLE_COMMAND, "full_scale": list(FULL_SCALE_COMMANDS)},
        "guardrail_scores": guardrail_partial,
    }
    gates = {
        "data_origin": data_origin,
        "synthetic": data_origin == "synthetic_fixture",
        "explained_model": explained_name,
        "shap_rows": int(len(shap_frame)),
        "shap_strata": shap_strata,
        "gates": {
            "gate_1_global": gate1,
            "gate_2_border": gate2,
            "gate_3_stability": gate3,
            "gate_4_parity": gate4,
        },
        "interactions": interactions_report,
        "mlflow_model": None if mlflow_dir is None else str(mlflow_dir),
        "mlflow_error": mlflow_error,
        "model_path": str(model_path),
    }
    _write(out_dir / "benchmark.json", benchmark)
    (out_dir / "benchmark.md").write_text(benchmark_markdown(benchmark))
    _write(out_dir / "ablation.json", ablation)
    _write(out_dir / "guardrail.json", guardrail)
    _write(out_dir / "shap_gates.json", gates)
    (out_dir / "shap_gates.md").write_text(gates_markdown(gates))
    return {"benchmark": benchmark, "gates": gates, "out_dir": str(out_dir)}


def _interaction_note(pipe, frame: pd.DataFrame, *, seed: int) -> dict:
    try:
        import shap

        _, names, matrix, _ = tree_shap_matrix(pipe, frame, max_rows=20, seed=seed)
        explainer = shap.TreeExplainer(pipe.named_steps["clf"])
        values = explainer.shap_interaction_values(matrix[: min(12, len(matrix))])
        return {"computed": True, "rows": int(min(12, len(matrix))), "n_features": len(names), "type": type(values).__name__}
    except Exception as exc:
        return {"computed": False, "error": str(exc)}


def _save_mlflow(model, frame: pd.DataFrame, path: Path):
    try:
        import mlflow
        from mlflow.models import infer_signature

        from .serving import NERiskPyfunc

        example = frame.loc[:, list(WIRE_FEATURES)].head(3).copy()
        for col in example.columns:
            if col not in ("precipitation_type", "road_type"):
                # Doubles so a missing weather value is not rejected as an integer schema.
                example[col] = pd.to_numeric(example[col], errors="coerce").astype(float)
        signature = infer_signature(example, model.predict_proba(example)[:, 1])
        if path.exists():
            import shutil

            shutil.rmtree(path)
        mlflow.pyfunc.save_model(
            str(path),
            python_model=NERiskPyfunc(model),
            signature=signature,
            input_example=example,
        )
        return path, None
    except Exception as exc:
        return None, str(exc)


def run_sample(out_dir: str | Path | None = None, **kwargs) -> dict:
    frame = make_synthetic_frame(seed=kwargs.get("seed", 42))
    dest = Path(out_dir) if out_dir else GENERATED_DIR / "fr7_sample"
    return run_experiment(frame, dest, sample=True, data_origin="synthetic_fixture", **kwargs)
