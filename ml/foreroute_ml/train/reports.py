"""JSON-friendly conversion and the benchmark / SHAP markdown reports."""
from __future__ import annotations

import numpy as np

SAMPLE_COMMAND = "python -m foreroute_ml.train --sample"
FULL_SCALE_COMMANDS = (
    "python -m foreroute_ml.roads --download ml/generated/osm/new-england-latest.osm.pbf "
    "--out ml/generated/roads/ne_roads.parquet",
    "python -m foreroute_ml.build --weather-source open-meteo --road-source osm "
    "--road-index ml/generated/roads/ne_roads.parquet",
    "python -m foreroute_ml.train --dataset ml/generated/full/ne_training_dataset.parquet",
)


def jsonable(obj):
    if isinstance(obj, dict):
        return {str(k): jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [jsonable(v) for v in obj]
    if isinstance(obj, np.ndarray):
        return jsonable(obj.tolist())
    if isinstance(obj, np.floating):
        value = float(obj)
        return None if not np.isfinite(value) else value
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, float):
        return None if not np.isfinite(obj) else obj
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    return obj


def _fmt(value) -> str:
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.4f}"
    return str(value)


def _metric_table(rows: list[tuple[str, dict]]) -> list[str]:
    header = "| Model | Split | n | PR-AUC | ROC-AUC | Brier | ECE | log-loss | top-decile lift |"
    sep = "|---|---|---:|---:|---:|---:|---:|---:|---:|"
    lines = [header, sep]
    for name, payload in rows:
        for split, metrics in payload.items():
            if not isinstance(metrics, dict) or "pr_auc" not in metrics:
                continue
            lines.append(
                "| {name} | {split} | {n} | {pr} | {roc} | {brier} | {ece} | {ll} | {lift} |".format(
                    name=name,
                    split=split,
                    n=metrics.get("n"),
                    pr=_fmt(metrics.get("pr_auc")),
                    roc=_fmt(metrics.get("roc_auc")),
                    brier=_fmt(metrics.get("brier")),
                    ece=_fmt(metrics.get("ece")),
                    ll=_fmt(metrics.get("log_loss")),
                    lift=_fmt(metrics.get("top_decile_lift")),
                )
            )
    return lines


def benchmark_markdown(report: dict) -> str:
    origin = report.get("data_origin")
    lines = ["# FR-7 benchmark", ""]
    if origin == "synthetic_fixture":
        lines += [
            "**Synthetic fixture.** These numbers are from `foreroute_ml.train.synthetic`, not the New England crash Parquets.",
            "",
        ]
    lines += [
        f"- Data origin: `{origin}`",
        f"- Label: `{report.get('label_col')}`",
        f"- Seed: `{report.get('seed')}`",
        f"- Selection split: `{report.get('selection_split')}` (test is not used to pick a model or a calibrator)",
        f"- Shipped model: `{report.get('shipped_model')}` / calibration `{report.get('shipped_calibration')}`",
        f"- lat/lon action: `{report.get('lat_lon_action')}`",
        "",
        "## Scores",
        "",
        "Figures are after calibration fit on `train_holdout`. Isotonic regression can show ECE 0 on that same split; the `test` row is the unseen-block score.",
        "",
    ]
    rows = []
    for name, payload in report.get("models", {}).items():
        rows.append((name, payload.get("splits", {})))
    lines += _metric_table(rows)
    lines += ["", "## Ablation on unseen spatial blocks (`test`)", ""]
    for name, payload in report.get("ablation", {}).items():
        test = (payload.get("splits") or {}).get("test") or {}
        lines.append(f"- `{name}`: PR-AUC {_fmt(test.get('pr_auc'))}, ROC-AUC {_fmt(test.get('roc_auc'))}")
    lines += [
        "",
        "## Reproduce",
        "",
        "Sample / fixture:",
        "",
        "```bash",
        SAMPLE_COMMAND,
        "```",
        "",
        "Full New England run (downloads are gitignored under `ml/generated/`):",
        "",
        "```bash",
        *FULL_SCALE_COMMANDS,
        "```",
        "",
    ]
    return "\n".join(lines)


def gates_markdown(report: dict) -> str:
    lines = ["# FR-7 four-gate SHAP report", ""]
    if report.get("data_origin") == "synthetic_fixture":
        lines += [
            "**Synthetic fixture.** Gate results below are from the sample generator, not the full crash set.",
            "",
        ]
    lines.append(f"- Explained model: `{report.get('explained_model')}`")
    lines.append("")
    for key in ("gate_1_global", "gate_2_border", "gate_3_stability", "gate_4_parity"):
        gate = report.get("gates", {}).get(key, {})
        lines.append(f"## {key}")
        lines.append("")
        lines.append(f"- Passed: `{gate.get('passed')}`")
        if key == "gate_1_global":
            lines.append(f"- Dynamic |SHAP| share: {_fmt(gate.get('dynamic_share'))}")
            lines.append(f"- Lookup |SHAP| share (history + lat/lon): {_fmt(gate.get('lookup_share'))}")
            for name, group in (gate.get("directional") or {}).items():
                best = group.get("best") or {}
                lines.append(
                    f"- {name}: passed `{group.get('passed')}` corr {_fmt(best.get('corr'))} ({best.get('feature')})"
                )
        if key == "gate_2_border":
            lines.append(f"- Action: `{gate.get('action')}`")
            lines.append(f"- Unseen-block degradation flag: `{gate.get('degrades_unseen_blocks')}`")
            lines.append(f"- State-proxy flag: `{gate.get('state_proxy_flag')}`")
            lines.append(f"- Border discontinuity: {_fmt(gate.get('border_discontinuity_score'))}")
        if key == "gate_3_stability":
            lines.append(f"- Status: `{gate.get('status')}`")
            lines.append(f"- Median Spearman: {_fmt(gate.get('median_spearman'))}")
        if key == "gate_4_parity":
            lines.append(f"- Reloaded max abs diff: {_fmt(gate.get('max_abs_diff_reloaded'))}")
            lines.append(f"- Column-shuffle max abs diff: {_fmt(gate.get('max_abs_diff_column_shuffle'))}")
            lines.append(f"- Reason codes deterministic: `{gate.get('reason_codes_deterministic')}`")
            lines.append(f"- Batch latency (s): {_fmt(gate.get('latency_s_batch'))}")
        lines.append("")
    return "\n".join(lines)
