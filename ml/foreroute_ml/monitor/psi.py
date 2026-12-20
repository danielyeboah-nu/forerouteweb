"""Population Stability Index (PSI) for numeric and categorical columns.

Handles constant-reference shifts, missing-value bins, and empty/all-missing
columns (explicit ``no_data`` status instead of a silent 0.0).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

import numpy as np
import pandas as pd

from .config import CATEGORICAL_WIRE, PSI_BINS, PSI_EPS


@dataclass
class PsiResult:
    """Structured PSI outcome for one column."""

    psi: float | None
    status: str  # "ok" | "no_data"
    missing_rate_ref: float
    missing_rate_cur: float
    n_ref: int
    n_cur: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @property
    def psi_or_zero(self) -> float:
        """Numeric view for ranking; ``no_data`` is not treated as healthy 0.0."""
        return float("nan") if self.psi is None else float(self.psi)


def _safe_pct(counts: np.ndarray) -> np.ndarray:
    total = float(counts.sum())
    if total <= 0:
        return np.full(len(counts), 1.0 / max(len(counts), 1))
    pct = counts.astype(float) / total
    return np.clip(pct, PSI_EPS, None)


def psi_from_pct(ref_pct: np.ndarray, cur_pct: np.ndarray) -> float:
    ref = np.clip(np.asarray(ref_pct, dtype=float), PSI_EPS, None)
    cur = np.clip(np.asarray(cur_pct, dtype=float), PSI_EPS, None)
    ref = ref / ref.sum()
    cur = cur / cur.sum()
    return float(np.sum((cur - ref) * np.log(cur / ref)))


def _numeric_edges(ref: np.ndarray, n_bins: int = PSI_BINS) -> np.ndarray:
    """Build histogram edges from finite reference values.

    A constant reference gets three bins (below / at / above) so a shift off
    the constant value is measurable instead of collapsing to PSI 0.
    """
    ref = ref[np.isfinite(ref)]
    if ref.size == 0:
        return np.asarray([-np.inf, np.inf], dtype=float)
    unique = np.unique(ref)
    if unique.size == 1:
        mid = float(unique[0])
        lo = np.nextafter(mid, -np.inf)
        hi = np.nextafter(mid, np.inf)
        return np.asarray([-np.inf, lo, hi, np.inf], dtype=float)
    quantiles = np.linspace(0.0, 1.0, n_bins + 1)
    edges = np.unique(np.quantile(ref, quantiles))
    if edges.size < 2:
        mid = float(edges[0]) if edges.size else 0.0
        lo = np.nextafter(mid, -np.inf)
        hi = np.nextafter(mid, np.inf)
        return np.asarray([-np.inf, lo, hi, np.inf], dtype=float)
    edges = edges.astype(float)
    edges[0] = -np.inf
    edges[-1] = np.inf
    return edges


def _missing_mask_numeric(values: np.ndarray) -> np.ndarray:
    return ~np.isfinite(values)


def _missing_mask_object(series: pd.Series) -> np.ndarray:
    return series.isna().to_numpy()


def _psi_with_missing_bin(
    ref_finite_counts: np.ndarray,
    cur_finite_counts: np.ndarray,
    ref_missing: int,
    cur_missing: int,
) -> float:
    ref_counts = np.concatenate([ref_finite_counts.astype(float), [float(ref_missing)]])
    cur_counts = np.concatenate([cur_finite_counts.astype(float), [float(cur_missing)]])
    return psi_from_pct(_safe_pct(ref_counts), _safe_pct(cur_counts))


def psi_numeric(reference: pd.Series, current: pd.Series, *, n_bins: int = PSI_BINS) -> PsiResult:
    ref = pd.to_numeric(reference, errors="coerce").to_numpy(dtype=float)
    cur = pd.to_numeric(current, errors="coerce").to_numpy(dtype=float)
    n_ref, n_cur = int(ref.size), int(cur.size)
    ref_miss = _missing_mask_numeric(ref)
    cur_miss = _missing_mask_numeric(cur)
    miss_ref = float(ref_miss.mean()) if n_ref else 1.0
    miss_cur = float(cur_miss.mean()) if n_cur else 1.0

    # No usable rows in either window, or no finite values in either window.
    if n_ref == 0 or n_cur == 0 or (ref_miss.all() and cur_miss.all()):
        return PsiResult(
            psi=None,
            status="no_data",
            missing_rate_ref=miss_ref,
            missing_rate_cur=miss_cur,
            n_ref=n_ref,
            n_cur=n_cur,
        )

    edges = _numeric_edges(ref[~ref_miss], n_bins=n_bins)
    ref_counts = np.histogram(ref[~ref_miss], bins=edges)[0]
    cur_counts = np.histogram(cur[~cur_miss], bins=edges)[0]
    # If reference had no finite values but current does, still flag no_data for
    # bin construction; missingness-only comparison is covered by the miss bin.
    if (~ref_miss).sum() == 0 and (~cur_miss).sum() == 0:
        return PsiResult(None, "no_data", miss_ref, miss_cur, n_ref, n_cur)

    value = _psi_with_missing_bin(
        ref_counts,
        cur_counts,
        int(ref_miss.sum()),
        int(cur_miss.sum()),
    )
    return PsiResult(value, "ok", miss_ref, miss_cur, n_ref, n_cur)


def psi_categorical(reference: pd.Series, current: pd.Series) -> PsiResult:
    ref = reference.astype("object")
    cur = current.astype("object")
    n_ref, n_cur = int(len(ref)), int(len(cur))
    ref_miss = _missing_mask_object(ref)
    cur_miss = _missing_mask_object(cur)
    miss_ref = float(ref_miss.mean()) if n_ref else 1.0
    miss_cur = float(cur_miss.mean()) if n_cur else 1.0

    if n_ref == 0 or n_cur == 0 or (ref_miss.all() and cur_miss.all()):
        return PsiResult(None, "no_data", miss_ref, miss_cur, n_ref, n_cur)

    ref_filled = ref.where(~ref.isna(), other="__missing__")
    cur_filled = cur.where(~cur.isna(), other="__missing__")
    cats = sorted(set(ref_filled.unique()) | set(cur_filled.unique()), key=lambda x: str(x))
    if not cats:
        return PsiResult(None, "no_data", miss_ref, miss_cur, n_ref, n_cur)
    ref_counts = np.asarray([(ref_filled == c).sum() for c in cats], dtype=float)
    cur_counts = np.asarray([(cur_filled == c).sum() for c in cats], dtype=float)
    value = psi_from_pct(_safe_pct(ref_counts), _safe_pct(cur_counts))
    return PsiResult(value, "ok", miss_ref, miss_cur, n_ref, n_cur)


def psi_column(
    reference: pd.Series,
    current: pd.Series,
    *,
    column: str,
    n_bins: int = PSI_BINS,
) -> PsiResult:
    if column in CATEGORICAL_WIRE:
        return psi_categorical(reference, current)
    return psi_numeric(reference, current, n_bins=n_bins)


def psi_frame(
    reference: pd.DataFrame,
    current: pd.DataFrame,
    columns: tuple[str, ...] | list[str],
    *,
    n_bins: int = PSI_BINS,
) -> dict[str, PsiResult]:
    out: dict[str, PsiResult] = {}
    for col in columns:
        if col not in reference.columns or col not in current.columns:
            continue
        out[col] = psi_column(reference[col], current[col], column=col, n_bins=n_bins)
    return out


def psi_values(results: dict[str, PsiResult]) -> dict[str, float]:
    """Map column → PSI float for ok columns only (skips ``no_data``)."""
    return {name: res.psi for name, res in results.items() if res.status == "ok" and res.psi is not None}


def no_data_columns(results: dict[str, PsiResult]) -> list[str]:
    return [name for name, res in results.items() if res.status == "no_data"]
