"""Route coverage rule (decided 2026-12-06): rate only when ≥ 80% of length is in coverage."""
from __future__ import annotations

import numpy as np

MIN_COVERAGE_FRACTION = 0.80


def route_coverage(segment_lengths, in_coverage) -> dict:
    lengths = np.asarray(segment_lengths, dtype=float)
    inside = np.asarray(in_coverage, dtype=bool)
    if lengths.size != inside.size:
        raise ValueError("segment_lengths and in_coverage must be the same length")
    total = float(lengths.sum())
    fraction = float(lengths[inside].sum() / total) if total > 0 else 0.0
    ok = fraction >= MIN_COVERAGE_FRACTION
    return {
        "coverage_fraction": fraction,
        "in_coverage": ok,
        "reason": "ok" if ok else "out_of_coverage",
    }
