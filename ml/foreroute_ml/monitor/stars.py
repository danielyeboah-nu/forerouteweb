"""Q26 star-bucket share shift between reference and current windows.

Tracks all 9 half-star levels from ``foreroute_ml.train.stars`` SSoT
(``5.0 … 1.0``, ``higher_stars_safer``).
"""
from __future__ import annotations

from typing import Iterable

import numpy as np
import pandas as pd

from ..train.stars import V1_STAR_LEVELS, stars_for_many
from .config import OUTPUT_PROBA_COL, STAR_CUTS


def _level_key(level: float) -> str:
    return f"{float(level):.1f}"


def star_shares(probs: Iterable[float], *, cuts=STAR_CUTS) -> dict[str, float]:
    stars = stars_for_many(list(probs), cuts=cuts)
    keys = [_level_key(level) for level in V1_STAR_LEVELS]
    if stars.size == 0:
        return {key: 0.0 for key in keys}
    counts = {key: 0 for key in keys}
    for s in stars:
        key = _level_key(s)
        if key in counts:
            counts[key] += 1
    total = float(stars.size)
    return {key: round(counts[key] / total, 6) for key in keys}


def star_bucket_shift(
    reference_probs: Iterable[float],
    current_probs: Iterable[float],
    *,
    cuts=STAR_CUTS,
) -> dict:
    ref = star_shares(reference_probs, cuts=cuts)
    cur = star_shares(current_probs, cuts=cuts)
    delta = {k: round(cur[k] - ref[k], 6) for k in ref}
    l1 = float(sum(abs(v) for v in delta.values()))
    return {
        "cuts": list(cuts),
        "levels": [float(level) for level in V1_STAR_LEVELS],
        "reference_shares": ref,
        "current_shares": cur,
        "share_delta": delta,
        "total_variation": round(0.5 * l1, 6),
    }


def star_bucket_shift_from_frames(
    reference: pd.DataFrame,
    current: pd.DataFrame,
    *,
    proba_col: str = OUTPUT_PROBA_COL,
    cuts=STAR_CUTS,
) -> dict:
    return star_bucket_shift(reference[proba_col], current[proba_col], cuts=cuts)
