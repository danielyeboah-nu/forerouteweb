"""One-command NE training dataset build (FR-6 / ML-4 + ML-5).

Examples:
  python -m foreroute_ml.build --sample
  python -m foreroute_ml.build
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from . import funnel, loaders, reconcile
from .config import (
    DEFAULT_SEED,
    GENERATED_DIR,
    HISTORY_DAYS,
    PR3_COMMIT,
    REPORTING_LAG_DAYS,
    STATES,
    TRAIN_SAMPLE_END,
    TRAIN_SAMPLE_START,
)
from .crash_count import build_crash_index, prior_year_crash_count
from .enrichment.road_class import get_road_enricher, normalize_road_source
from .enrichment.weather import get_weather_enricher, normalize_weather_source
from .labels import attach_labels
from .negatives import synthesize_negatives
from .splits import assign_splits, leakage_report


def _funnel_table(per_state_steps: dict[str, list[tuple[str, int]]]) -> dict:
    steps = [n for n, _ in per_state_steps[STATES[0]]]
    table = {}
    for i, name in enumerate(steps):
        row = {s: per_state_steps[s][i][1] for s in STATES}
        row["total"] = sum(row.values())
        table[name] = row
    return table


def _year_breakdown(df: pd.DataFrame) -> dict:
    out = {}
    for s in STATES:
        sub = df[df["state"] == s]
        years = sub["local_ts"].dt.year.value_counts().sort_index()
        out[s] = {int(y): int(c) for y, c in years.items()}
    return out


def _road_breakdown(df: pd.DataFrame) -> dict:
    out = {}
    for s in STATES:
        sub = df[df["state"] == s]
        if "road_type" not in sub.columns:
            out[s] = {}
            continue
        out[s] = {str(k): int(v) for k, v in sub["road_type"].value_counts().items()}
    return out


def _split_counts(df: pd.DataFrame) -> dict:
    out = {"by_split": {}, "by_state_split": {}}
    for split, g in df.groupby("split"):
        out["by_split"][str(split)] = int(len(g))
    for (state, split), g in df.groupby(["state", "split"]):
        out["by_state_split"].setdefault(str(state), {})[str(split)] = int(len(g))
    return out


def pull_lfs_if_needed() -> None:
    path = loaders._path("normalized", "ME")
    if not path.exists():
        raise FileNotFoundError(f"missing {path}; clone the repo data first")
    with open(path, "rb") as f:
        head = f.read(40)
    if not head.startswith(b"version https://git-lfs"):
        return
    import subprocess

    repo_root = Path(__file__).resolve().parents[2]
    cmd = ["git", "lfs", "pull", "--include=ml/data/new_england/**"]
    print(f"[lfs] {path} is a pointer; running {' '.join(cmd)}", flush=True)
    subprocess.run(cmd, cwd=repo_root, check=True)


def build_positives(sample_n: int | None = None, seed: int = DEFAULT_SEED) -> tuple[pd.DataFrame, dict]:
    per_state_steps = {}
    frames = []
    for state in STATES:
        df = funnel.load_state_frame(state)
        df["state"] = state
        cleaned, steps = funnel.run(state, df)
        per_state_steps[state] = steps
        if sample_n is not None and len(cleaned) > sample_n:
            cleaned = cleaned.sample(n=sample_n, random_state=seed).sort_index()
        frames.append(cleaned)
    positives = pd.concat(frames, ignore_index=True)
    positives = attach_labels(positives)
    positives["is_negative"] = False
    meta = {
        "funnel": _funnel_table(per_state_steps),
        "funnel_steps_per_state": {
            s: [{"step": n, "rows": r} for n, r in steps] for s, steps in per_state_steps.items()
        },
        "sample_n_per_state": sample_n,
    }
    return positives, meta


def run_build(
    *,
    sample: bool = False,
    sample_n: int = 2000,
    seed: int = DEFAULT_SEED,
    out_dir: Path | None = None,
    weather: str = "stub",
    road: str = "stub",
    weather_cache: Path | None = None,
    weather_offline: bool = False,
    weather_grid_deg: float = 0.1,
    road_index: Path | None = None,
    skip_negatives: bool = False,
    skip_crash_count: bool = False,
) -> dict:
    pull_lfs_if_needed()
    out_dir = Path(out_dir) if out_dir else GENERATED_DIR / ("sample" if sample else "full")
    out_dir.mkdir(parents=True, exist_ok=True)

    print("[1/7] reconciling PR #3 parquet counts vs validation_report.json", flush=True)
    rec = reconcile.reconcile()
    if not rec["all_match"]:
        raise SystemExit("parquet / validation_report reconciliation failed")

    print("[2/7] loading + filtering positives", flush=True)
    positives, funnel_meta = build_positives(sample_n=sample_n if sample else None, seed=seed)

    print("[3/7] assigning temporal + spatial splits", flush=True)
    positives = assign_splits(positives)
    model_positives = positives[positives["temporal_split"].isin(["train", "test"])].copy()

    print("[4/7] synthesizing negatives" if not skip_negatives else "[4/7] skipping negatives", flush=True)
    rd = get_road_enricher(road, index_path=road_index)
    if skip_negatives:
        negatives = model_positives.iloc[0:0].copy()
    else:
        snap_index = getattr(rd, "index", None)
        negatives = synthesize_negatives(model_positives, positives, seed=seed, road_index=snap_index)
        if len(negatives):
            negatives = assign_splits(negatives)

    combined = pd.concat([model_positives, negatives], ignore_index=True)

    print("[5/7] attaching prior_year_crash_count", flush=True)
    if skip_crash_count:
        combined["prior_year_crash_count"] = 0
    else:
        # Index population = all filtered crashes (includes 2021 history rows).
        index = build_crash_index(positives)
        combined["prior_year_crash_count"] = prior_year_crash_count(combined, index)

    print("[6/7] enrichment (weather + road class)", flush=True)
    wx = get_weather_enricher(
        weather,
        cache_dir=weather_cache,
        cache_only=weather_offline,
        grid_deg=weather_grid_deg,
    )
    combined = wx.attach(combined)
    combined = rd.attach(combined)
    combined["hour_of_day"] = combined["local_ts"].dt.hour.astype("Int64")
    combined["day_of_week"] = combined["local_ts"].dt.dayofweek.astype("Int64")
    combined["month"] = combined["local_ts"].dt.month.astype("Int64")
    combined["segment_distance_m"] = 1000.0

    print("[7/7] writing outputs + reports", flush=True)
    dataset_path = out_dir / "ne_training_dataset.parquet"
    combined.to_parquet(dataset_path, index=False)

    leak = leakage_report(combined[~combined["is_negative"].astype(bool)])
    summary = {
        "commit_pr3": PR3_COMMIT,
        "seed": seed,
        "sample_mode": sample,
        "sample_n_per_state": sample_n if sample else None,
        "reporting_lag_days": REPORTING_LAG_DAYS,
        "history_days": HISTORY_DAYS,
        "train_sample_window": [TRAIN_SAMPLE_START, TRAIN_SAMPLE_END],
        "weather_source": wx.source,
        "road_class_source": rd.source,
        "reconciliation": {
            "all_match": rec["all_match"],
            "states": {
                s: {
                    "validation_normalized_rows": rec["states"][s]["validation_normalized_rows"],
                    "parquet_normalized_rows": rec["states"][s]["parquet_normalized_rows"],
                }
                for s in STATES
            },
            "total_parquet_rows": rec["total_parquet_rows"],
        },
        "funnel": funnel_meta["funnel"],
        "positives_after_filters": {s: int((positives["state"] == s).sum()) for s in STATES},
        "positives_total": int(len(positives)),
        "model_positives": int(len(model_positives)),
        "labels": {
            "label_all": int(positives["label_all"].sum()),
            "label_injury_plus": int(positives["label_injury_plus"].sum()),
        },
        "per_year": _year_breakdown(positives),
        "road_class": _road_breakdown(combined),
        "negatives": int(len(negatives)),
        "splits": _split_counts(combined),
        "leakage": leak,
        "dataset_path": str(dataset_path),
        "rows_written": int(len(combined)),
    }

    (out_dir / "reconciliation_summary.json").write_text(json.dumps(summary, indent=2, default=str))
    (out_dir / "reconciliation_summary.md").write_text(_summary_md(summary))
    _write_dataset_card(out_dir / "DATASET_CARD.md", summary)
    # Small committed-friendly copy under audit/ when full build succeeds.
    if not sample:
        audit = Path(__file__).resolve().parent.parent / "audit"
        audit.mkdir(exist_ok=True)
        slim = {k: summary[k] for k in summary if k != "funnel_steps_per_state"}
        (audit / "reconciliation_summary.json").write_text(json.dumps(slim, indent=2, default=str))
        (audit / "reconciliation_summary.md").write_text(_summary_md(summary))

    print(_summary_md(summary))
    print(f"wrote {dataset_path} ({len(combined):,} rows)", flush=True)
    if leak["spatial_leakage"] or not leak["temporal_ok"]:
        raise SystemExit("leakage check failed")
    return summary


def _summary_md(s: dict) -> str:
    lines = [
        "# NE training dataset reconciliation summary",
        "",
        f"- PR #3 commit: `{s['commit_pr3']}`",
        f"- Sample mode: `{s['sample_mode']}`",
        f"- Seed: `{s['seed']}`",
        f"- Reporting lag L: {s['reporting_lag_days']} d; history: {s['history_days']} d",
        f"- Train sample window (local): {s['train_sample_window'][0]} .. {s['train_sample_window'][1]}",
        f"- Weather source: {s['weather_source']}",
        f"- Road-class source: {s['road_class_source']}",
        "",
        "## Parquet vs validation_report (before filters)",
        "",
        "| State | validation_normalized_rows | parquet_normalized_rows |",
        "|---|---:|---:|",
    ]
    for st, row in s["reconciliation"]["states"].items():
        lines.append(
            f"| {st} | {row['validation_normalized_rows']:,} | {row['parquet_normalized_rows']:,} |"
        )
    lines += [
        f"| **Total** | | **{s['reconciliation']['total_parquet_rows']:,}** |",
        "",
        "## Filter funnel (rows after each step)",
        "",
    ]
    funnel_tbl = s["funnel"]
    states = list(STATES)
    lines.append("| Step | " + " | ".join(states) + " | Total |")
    lines.append("|---|" + "---:|" * (len(states) + 1))
    for step, row in funnel_tbl.items():
        lines.append(
            f"| {step} | "
            + " | ".join(f"{row[st]:,}" for st in states)
            + f" | {row['total']:,} |"
        )
    lines += [
        "",
        "## Labels (positives after filters)",
        "",
        f"- label_all: {s['labels']['label_all']:,}",
        f"- label_injury_plus: {s['labels']['label_injury_plus']:,}",
        f"- model positives (train/test window): {s.get('model_positives', 0):,}",
        "",
        "## Split counts (modeling rows)",
        "",
        "| Split | Rows |",
        "|---|---:|",
    ]
    for split, n in sorted(s["splits"]["by_split"].items()):
        lines.append(f"| {split} | {n:,} |")
    lines += [
        "",
        f"- Negatives synthesized: {s['negatives']:,}",
        f"- Spatial leakage: {s['leakage']['spatial_leakage']} "
        f"(shared blocks={s['leakage']['n_shared_spatial_blocks']})",
        f"- Temporal OK: {s['leakage']['temporal_ok']}",
        f"- Dataset rows written: {s['rows_written']:,}",
        f"- Path: `{s['dataset_path']}`",
        "",
    ]
    return "\n".join(lines)


def _write_dataset_card(path: Path, s: dict) -> None:
    lines = [
        "# ForeRoute NE training dataset card",
        "",
        "| | |",
        "|---|---|",
        "| Status | Built by `python -m foreroute_ml.build` |",
        f"| Source | PR #3 `{s['commit_pr3']}` normalized Parquets |",
        f"| Sample mode | `{s['sample_mode']}` |",
        f"| Seed | `{s['seed']}` |",
        f"| Weather | {s['weather_source']} |",
        f"| Road class | {s['road_class_source']} |",
        "",
        "Animal crashes are kept (Q5). Primary label = all crashes; injury+ alongside (Q6).",
        "",
        "See `reconciliation_summary.md` for the full filter funnel and split counts.",
        "",
        "## Per-year positives (after filters)",
        "",
    ]
    years = sorted({y for st in s["per_year"].values() for y in st})
    lines.append("| State | " + " | ".join(str(y) for y in years) + " |")
    lines.append("|---|" + "---:|" * len(years))
    for st in STATES:
        row = s["per_year"].get(st, {})
        lines.append("| " + st + " | " + " | ".join(f"{row.get(y, 0):,}" for y in years) + " |")
    lines += ["", "## Road-class breakdown (modeling rows)", ""]
    keys = ["unknown", "highway", "arterial", "residential", "bridge", "tunnel"]
    lines.append("| State | " + " | ".join(keys) + " |")
    lines.append("|---|" + "---:|" * len(keys))
    for st in STATES:
        row = s["road_class"].get(st, {})
        lines.append("| " + st + " | " + " | ".join(f"{row.get(k, 0):,}" for k in keys) + " |")
    path.write_text("\n".join(lines) + "\n")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Build the New England training dataset (FR-6)")
    ap.add_argument("--sample", action="store_true", help="Fast mode: up to N positives per state")
    ap.add_argument("--sample-n", type=int, default=2000, help="Per-state cap when --sample")
    ap.add_argument("--seed", type=int, default=DEFAULT_SEED)
    ap.add_argument("--out", type=str, default=None, help="Output directory (default ml/generated/{sample|full})")
    ap.add_argument("--weather-source", default=None, help="open-meteo|stub")
    ap.add_argument("--weather", default=None, help="Legacy alias of --weather-source")
    ap.add_argument("--weather-cache", default=None, help="Parquet cache directory for Open-Meteo cells")
    ap.add_argument("--weather-offline", action="store_true", help="Cache-only weather; missing hours stay null")
    ap.add_argument("--weather-grid-deg", type=float, default=0.1)
    ap.add_argument("--road-source", default=None, help="osm|stub")
    ap.add_argument("--road", default=None, help="Legacy alias of --road-source")
    ap.add_argument("--road-index", default=None, help="Shared road-class Parquet from foreroute_ml.roads")
    ap.add_argument("--skip-negatives", action="store_true")
    ap.add_argument("--skip-crash-count", action="store_true")
    args = ap.parse_args(argv)
    weather_name = normalize_weather_source(args.weather_source or args.weather or "stub")
    road_name = normalize_road_source(args.road_source or args.road or "stub")
    cache = Path(args.weather_cache) if args.weather_cache else GENERATED_DIR / "weather_cache"
    run_build(
        sample=args.sample,
        sample_n=args.sample_n,
        seed=args.seed,
        out_dir=Path(args.out) if args.out else None,
        weather=weather_name,
        road=road_name,
        weather_cache=cache if weather_name == "open-meteo" else None,
        weather_offline=args.weather_offline,
        weather_grid_deg=args.weather_grid_deg,
        road_index=Path(args.road_index) if args.road_index else None,
        skip_negatives=args.skip_negatives,
        skip_crash_count=args.skip_crash_count,
    )


if __name__ == "__main__":
    main()
