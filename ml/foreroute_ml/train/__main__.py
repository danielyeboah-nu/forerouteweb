"""Train, calibrate, ablate, and run the four SHAP gates.

Sample (no crash Parquet, no network):

    python -m foreroute_ml.train --sample

Full scale, after the dataset build:

    python -m foreroute_ml.train --dataset ml/generated/full/ne_training_dataset.parquet
"""
from __future__ import annotations

import argparse
from pathlib import Path

from ..config import DEFAULT_SEED, GENERATED_DIR
from .models import available_model_names
from .run import run_experiment, run_sample


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="FR-7 New England crash-risk training")
    parser.add_argument("--sample", action="store_true", help="Train on the deterministic synthetic fixture")
    parser.add_argument("--dataset", type=Path, default=None, help="Parquet or CSV with the 15 wire columns and split")
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--label", default="label_all")
    parser.add_argument("--models", default=",".join(available_model_names()))
    parser.add_argument("--n-estimators", type=int, default=None)
    parser.add_argument("--save-mlflow", action="store_true")
    parser.add_argument("--interactions", action="store_true")
    parser.add_argument("--shap-rows", type=int, default=2000, help="Uniform SHAP rows; targeted gate strata are added on top")
    args = parser.parse_args(argv)
    models = tuple(part.strip() for part in args.models.split(",") if part.strip())
    if args.sample:
        out = args.out or (GENERATED_DIR / "fr7_sample")
        result = run_sample(
            out,
            seed=args.seed,
            models=models,
            label_col=args.label,
            n_estimators=args.n_estimators,
            save_mlflow=args.save_mlflow,
            interactions=args.interactions,
        )
    else:
        if args.dataset is None:
            raise SystemExit("pass --dataset or --sample")
        import pandas as pd

        frame = pd.read_parquet(args.dataset) if args.dataset.suffix == ".parquet" else pd.read_csv(args.dataset)
        out = args.out or (GENERATED_DIR / "fr7")
        result = run_experiment(
            frame,
            out,
            sample=False,
            seed=args.seed,
            models=models,
            label_col=args.label,
            n_estimators=args.n_estimators,
            save_mlflow=args.save_mlflow,
            interactions=args.interactions or True,
            data_origin="dataset_file",
            shap_rows=args.shap_rows,
        )
    gates = result["gates"]["gates"]
    print(f"[fr7] wrote {result['out_dir']}")
    print(f"[fr7] shipped {result['benchmark']['shipped_model']} ({result['benchmark']['shipped_calibration']})")
    for name, gate in gates.items():
        print(f"[fr7] {name}: passed={gate.get('passed')}")


if __name__ == "__main__":
    main()
