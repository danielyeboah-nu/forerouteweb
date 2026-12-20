"""Retrain-trigger evaluator: PSI > threshold on any active feature or output probability."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd

from ..schema import WIRE_FEATURES
from .config import (
    ACTIVE_WIRE_FEATURES,
    MODEL_STATES,
    OUTPUT_PROBA_COL,
    PSI_THRESHOLD_DEFAULT,
    WIRE_IGNORED_V1,
)
from .psi import PsiResult, no_data_columns, psi_column, psi_frame, psi_values
from .stars import star_bucket_shift_from_frames


def _fmt_psi(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{value:.4f}"


def _psi_maps(results: dict[str, PsiResult]) -> tuple[dict[str, float], dict[str, dict]]:
    values = psi_values(results)
    detail = {name: res.to_dict() for name, res in results.items()}
    return values, detail


@dataclass
class RetrainDecision:
    trigger: bool
    psi_threshold: float
    reference_n: int
    current_n: int
    active_features: list[str]
    wire_ignored_features: list[str]
    overall_psi: dict[str, float]
    output_psi: float | None
    breached: list[str]
    per_state: dict[str, Any] = field(default_factory=dict)
    star_bucket_shift: dict[str, Any] = field(default_factory=dict)
    wire_quality_psi: dict[str, float] = field(default_factory=dict)
    column_status: dict[str, dict] = field(default_factory=dict)
    no_data_columns: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

    def to_json(self, *, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent) + "\n"

    def to_markdown(self) -> str:
        lines = [
            "# ForeRoute NE retrain trigger",
            "",
            f"- Decision: **{'TRIGGER' if self.trigger else 'hold'}**",
            f"- Rule: PSI > {self.psi_threshold} on any active wire feature or `{OUTPUT_PROBA_COL}`",
            f"- Reference n = {self.reference_n:,} · current n = {self.current_n:,}",
            f"- Active features ({len(self.active_features)}): {', '.join(self.active_features)}",
            f"- Wire-only ignored ({len(self.wire_ignored_features)}): "
            + (", ".join(self.wire_ignored_features) if self.wire_ignored_features else "(none)"),
            "",
            "## Breaches",
        ]
        if self.breached:
            for name in self.breached:
                if name == OUTPUT_PROBA_COL:
                    value = self.output_psi
                else:
                    value = self.overall_psi.get(name)
                lines.append(f"- `{name}` PSI = {_fmt_psi(value)}")
        else:
            lines.append("- none")

        if self.no_data_columns:
            lines.extend(["", "## No-data columns"])
            for name in self.no_data_columns:
                status = self.column_status.get(name, {})
                lines.append(
                    f"- `{name}`: status=no_data "
                    f"(missing_ref={status.get('missing_rate_ref', 'n/a')}, "
                    f"missing_cur={status.get('missing_rate_cur', 'n/a')})"
                )

        lines.extend(["", "## Overall PSI (active features)"])
        for name, value in sorted(self.overall_psi.items(), key=lambda kv: (-kv[1], kv[0])):
            flag = " ⚠" if value > self.psi_threshold else ""
            lines.append(f"- `{name}`: {value:.4f}{flag}")
        out_flag = ""
        if self.output_psi is not None and self.output_psi > self.psi_threshold:
            out_flag = " ⚠"
        lines.append(f"- `{OUTPUT_PROBA_COL}`: {_fmt_psi(self.output_psi)}{out_flag}")

        if self.wire_quality_psi:
            lines.extend(["", "## Wire quality PSI (all 15 columns, informational)"])
            for name, value in sorted(self.wire_quality_psi.items(), key=lambda kv: (-kv[1], kv[0])):
                role = "ignored" if name in self.wire_ignored_features else "active"
                lines.append(f"- `{name}` ({role}): {value:.4f}")

        lines.extend(["", "## Per-state PSI max"])
        for state, block in self.per_state.items():
            if block.get("skipped"):
                ref_n = block.get("reference_n", 0)
                cur_n = block.get("current_n", 0)
                lines.append(
                    f"- `{state}`: skipped (0 rows / absent slice; "
                    f"ref_n={ref_n}, cur_n={cur_n})"
                )
                continue
            max_feat = block.get("max_feature")
            max_psi = block.get("max_psi")
            out_psi = block.get("output_psi")
            trig = block.get("trigger")
            feat_label = max_feat if max_feat is not None else "n/a"
            lines.append(
                f"- `{state}`: max active PSI = {_fmt_psi(max_psi)} (`{feat_label}`), "
                f"output PSI = {_fmt_psi(out_psi)}, trigger={trig}"
            )

        shares = self.star_bucket_shift
        if shares:
            lines.extend(
                [
                    "",
                    "## Q26 star-bucket share shift (9 half-star levels)",
                    f"- cuts: {shares.get('cuts')}",
                    f"- levels: {shares.get('levels')}",
                    f"- total variation: {shares.get('total_variation')}",
                    f"- reference shares: {shares.get('reference_shares')}",
                    f"- current shares: {shares.get('current_shares')}",
                    f"- delta: {shares.get('share_delta')}",
                ]
            )
        for note in self.notes:
            lines.append(f"- note: {note}")
        lines.append("")
        return "\n".join(lines)


def _slice_state(frame: pd.DataFrame, state: str) -> pd.DataFrame:
    if "state" not in frame.columns:
        return frame.iloc[0:0].copy()
    return frame.loc[frame["state"].astype(str).str.upper() == state].copy()


def _breached_from_psi(results: dict[str, PsiResult], threshold: float) -> list[str]:
    return [
        name
        for name, res in results.items()
        if res.status == "ok" and res.psi is not None and res.psi > threshold
    ]


def evaluate_retrain_trigger(
    reference: pd.DataFrame,
    current: pd.DataFrame,
    *,
    psi_threshold: float = PSI_THRESHOLD_DEFAULT,
    active_features: tuple[str, ...] | list[str] = ACTIVE_WIRE_FEATURES,
    wire_features: tuple[str, ...] | list[str] = WIRE_FEATURES,
    ignored_features: tuple[str, ...] | list[str] = WIRE_IGNORED_V1,
    proba_col: str = OUTPUT_PROBA_COL,
    states: tuple[str, ...] = MODEL_STATES,
) -> RetrainDecision:
    """Return a structured retrain decision for NE drift monitoring.

    Active-feature PSI drives the trigger. Wire-only ignored columns are still
    summarized for data-quality visibility but never trip the retrain rule.
    """
    active = tuple(active_features)
    overall_results = psi_frame(reference, current, active)
    output_result = psi_column(reference[proba_col], current[proba_col], column=proba_col)
    quality_results = psi_frame(reference, current, wire_features)

    overall, overall_detail = _psi_maps(overall_results)
    quality, quality_detail = _psi_maps(quality_results)
    column_status = {**quality_detail, **overall_detail, proba_col: output_result.to_dict()}
    missing = sorted(set(no_data_columns(overall_results) + no_data_columns(quality_results)))
    if output_result.status == "no_data":
        missing = sorted(set(missing + [proba_col]))

    breached = _breached_from_psi(overall_results, psi_threshold)
    output_psi = output_result.psi
    if output_result.status == "ok" and output_psi is not None and output_psi > psi_threshold:
        breached.append(proba_col)

    per_state: dict[str, Any] = {}
    for state in states:
        ref_s = _slice_state(reference, state)
        cur_s = _slice_state(current, state)
        if len(ref_s) == 0 or len(cur_s) == 0:
            per_state[state] = {
                "reference_n": int(len(ref_s)),
                "current_n": int(len(cur_s)),
                "psi": {},
                "output_psi": None,
                "max_feature": None,
                "max_psi": None,
                "breached": [],
                "trigger": False,
                "skipped": True,
            }
            continue
        state_results = psi_frame(ref_s, cur_s, active)
        state_psi = psi_values(state_results)
        state_out_res = psi_column(ref_s[proba_col], cur_s[proba_col], column=proba_col)
        state_out = state_out_res.psi
        max_feature = max(state_psi, key=state_psi.get) if state_psi else None
        max_psi = state_psi[max_feature] if max_feature else None
        state_breach = _breached_from_psi(state_results, psi_threshold)
        if state_out_res.status == "ok" and state_out is not None and state_out > psi_threshold:
            state_breach.append(proba_col)
        per_state[state] = {
            "reference_n": int(len(ref_s)),
            "current_n": int(len(cur_s)),
            "psi": state_psi,
            "output_psi": state_out,
            "max_feature": max_feature,
            "max_psi": max_psi,
            "breached": state_breach,
            "trigger": bool(state_breach),
            "skipped": False,
            "no_data_columns": no_data_columns(state_results),
        }

    notes = []
    if ignored_features:
        notes.append(
            f"v1 ignores {list(ignored_features)} in the model; "
            "those columns are excluded from the retrain PSI rule."
        )
    if missing:
        notes.append(
            f"no_data columns (empty/all-missing; not scored as healthy 0.0 PSI): {missing}"
        )

    return RetrainDecision(
        trigger=bool(breached),
        psi_threshold=float(psi_threshold),
        reference_n=int(len(reference)),
        current_n=int(len(current)),
        active_features=list(active),
        wire_ignored_features=list(ignored_features),
        overall_psi=overall,
        output_psi=output_psi,
        breached=breached,
        per_state=per_state,
        star_bucket_shift=star_bucket_shift_from_frames(reference, current, proba_col=proba_col),
        wire_quality_psi=quality,
        column_status=column_status,
        no_data_columns=missing,
        notes=notes,
    )


def write_trigger_artifacts(decision: RetrainDecision, out_dir: str | Path) -> dict[str, Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    json_path = out / "retrain_trigger.json"
    md_path = out / "retrain_trigger.md"
    json_path.write_text(decision.to_json())
    md_path.write_text(decision.to_markdown())
    return {"json": json_path, "markdown": md_path}
