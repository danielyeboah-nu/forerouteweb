"""
Regenerate the four Evidently monitoring reports.

New England (FR-8, preferred)
  · python regenerate_evidently_reports.py --sample
  · python regenerate_evidently_reports.py --dataset … --model …

Boston legacy (backward compatible default when no NE flags are passed)
  · Loads ForeRoute-BostonRisk@production and boston_crash_dataset.csv
  · Same four HTML filenames under ml/reports/

Reports produced
  · 01_data_drift.html
  · 02_data_quality.html
  · 03_output_drift.html
  · 04_classification_performance.html
"""

from __future__ import annotations

import argparse
from pathlib import Path

from foreroute_ml.monitor.config import PSI_THRESHOLD_DEFAULT

PROJECT = Path(__file__).resolve().parent
TRACKING_URI = f"sqlite:///{PROJECT / 'mlflow.db'}"
BOSTON_DATA = PROJECT / "data" / "boston_crash_dataset.csv"
REPORTS_DIR = PROJECT / "reports"

FEATURE_COLS = [
    "temperature", "precipitation_type", "precipitation_intensity",
    "wind_speed", "visibility", "humidity", "dew_point",
    "road_type", "segment_distance_m",
    "lat", "lon", "hour_of_day", "day_of_week", "month",
    "prior_year_crash_count",
]
CLASSIFICATION_THRESHOLD = 0.35  # Matches REPORT.md § 9.4 (Boston legacy)


def load_boston_pipeline():
    import mlflow
    import mlflow.pyfunc
    from mlflow.tracking import MlflowClient

    mlflow.set_tracking_uri(TRACKING_URI)
    client = MlflowClient()
    mv = client.get_model_version_by_alias("ForeRoute-BostonRisk", "production")
    pyfunc_model = mlflow.pyfunc.load_model(f"runs:/{mv.run_id}/model")
    return pyfunc_model.unwrap_python_model().pipe, mv.run_id, mv.version


def run_boston_legacy(out_dir: Path) -> None:
    from foreroute_ml.monitor.reports import run_boston_legacy as _run

    print(f"[mlflow] tracking_uri={TRACKING_URI}")
    pipe, run_id, version = load_boston_pipeline()
    print(f"[model ] ForeRoute-BostonRisk v{version} from run {run_id}")
    print(f"[data  ] {BOSTON_DATA}")
    result = _run(
        data_path=BOSTON_DATA,
        model=pipe,
        out_dir=out_dir,
        feature_cols=FEATURE_COLS,
        threshold=CLASSIFICATION_THRESHOLD,
    )
    for name, path in result["report_paths"].items():
        size_mb = path.stat().st_size / 1_048_576
        print(f"  → wrote {name} ({size_mb:.1f} MB)")
    print(f"[done  ] Boston legacy reports in {out_dir}")


def run_ne(args: argparse.Namespace) -> None:
    from foreroute_ml.monitor.reports import run_ne_monitoring

    out = args.out or (PROJECT / "reports")
    result = run_ne_monitoring(
        sample=args.sample,
        dataset=args.dataset,
        model_path=args.model,
        out_dir=out,
        psi_threshold=args.psi_threshold,
        current_split=args.current_split,
        label_col=args.label,
        seed=args.seed,
        write_reports=True,
        write_trigger=not args.no_trigger,
    )
    decision = result["decision"]
    print(f"[ne    ] origin={result['origin']}")
    print(f"[ne    ] trigger={decision.trigger} breached={decision.breached}")
    for name, path in (result.get("report_paths") or {}).items():
        size_mb = path.stat().st_size / 1_048_576
        print(f"  → wrote {name} ({size_mb:.1f} MB)")
    print(f"[done  ] NE reports in {out}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Regenerate Evidently monitoring reports")
    parser.add_argument("--sample", action="store_true", help="NE sample fixture mode (FR-8)")
    parser.add_argument("--dataset", type=Path, default=None, help="NE dataset parquet/CSV")
    parser.add_argument("--model", type=Path, default=None, help="NE joblib / MLflow model")
    parser.add_argument("--out", type=Path, default=None, help="Output directory (default: ml/reports)")
    parser.add_argument("--psi-threshold", type=float, default=PSI_THRESHOLD_DEFAULT)
    parser.add_argument("--current-split", default="test")
    parser.add_argument("--label", default="label_all")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--no-trigger", action="store_true")
    parser.add_argument(
        "--boston",
        action="store_true",
        help="Force Boston legacy path even if NE flags are present",
    )
    args = parser.parse_args(argv)

    ne_mode = (args.sample or args.dataset is not None) and not args.boston
    if ne_mode:
        if not args.sample and args.model is None:
            raise SystemExit("NE mode with --dataset also needs --model")
        run_ne(args)
        return

    run_boston_legacy(args.out or REPORTS_DIR)


if __name__ == "__main__":
    main()
