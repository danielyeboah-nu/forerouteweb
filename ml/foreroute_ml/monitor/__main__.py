"""CLI for New England drift monitoring and the PSI retrain trigger.

Sample (fast, offline fixture):

    python -m foreroute_ml.monitor --sample --out ml/generated/fr8_sample

Full NE run:

    python -m foreroute_ml.monitor \\
        --dataset ml/generated/full/ne_training_dataset.parquet \\
        --model ml/generated/fr7/model.joblib \\
        --out ml/generated/fr8
"""
from __future__ import annotations

import argparse
from pathlib import Path

from ..config import DEFAULT_SEED, GENERATED_DIR
from .config import PSI_THRESHOLD_DEFAULT
from .reports import run_ne_monitoring


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="FR-8 New England drift monitoring + retrain trigger")
    parser.add_argument("--sample", action="store_true", help="Synthetic fixture + fitted sample model")
    parser.add_argument("--dataset", type=Path, default=None, help="NE training parquet/CSV with split column")
    parser.add_argument("--model", type=Path, default=None, help="joblib CalibratedModel or MLflow model dir")
    parser.add_argument("--out", type=Path, default=None, help="Report output directory")
    parser.add_argument("--psi-threshold", type=float, default=PSI_THRESHOLD_DEFAULT)
    parser.add_argument("--current-split", default="test", help="Split used as the current window")
    parser.add_argument("--label", default="label_all")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--no-reports", action="store_true", help="Skip Evidently HTML (PSI trigger only)")
    parser.add_argument("--no-trigger", action="store_true", help="Skip retrain_trigger.json/md")
    args = parser.parse_args(argv)

    if not args.sample and args.dataset is None:
        raise SystemExit("pass --sample or --dataset")
    if not args.sample and args.model is None:
        raise SystemExit("full runs need --model")

    out = args.out or (GENERATED_DIR / ("fr8_sample" if args.sample else "fr8"))
    result = run_ne_monitoring(
        sample=args.sample,
        dataset=args.dataset,
        model_path=args.model,
        out_dir=out,
        psi_threshold=args.psi_threshold,
        current_split=args.current_split,
        label_col=args.label,
        seed=args.seed,
        write_reports=not args.no_reports,
        write_trigger=not args.no_trigger,
    )
    decision = result["decision"]
    print(f"[fr8] origin={result['origin']}")
    print(f"[fr8] wrote {out}")
    def _fmt(value):
        return "n/a" if value is None else f"{value:.4f}"

    print(f"[fr8] trigger={decision.trigger} breached={decision.breached}")
    print(f"[fr8] output_psi={_fmt(decision.output_psi)} threshold={decision.psi_threshold}")
    if decision.no_data_columns:
        print(f"[fr8] no_data={decision.no_data_columns}")
    for state, block in decision.per_state.items():
        if block.get("skipped"):
            print(f"[fr8] {state}: skipped (empty slice)")
        else:
            print(
                f"[fr8] {state}: max_psi={_fmt(block['max_psi'])} "
                f"({block['max_feature']}) output={_fmt(block['output_psi'])} trigger={block['trigger']}"
            )


if __name__ == "__main__":
    main()
