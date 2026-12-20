"""Score-to-star mapping.

NE v1 cuts and the probability→star map are owned by `foreroute_ml.train.stars`
(single source of truth). This module keeps the pluggable `StarThresholds`
artifact / aggregators and the PR #10 schema (`direction`, `schema_version: 1`,
ascending levels). `from_json` ignores unknown metadata keys such as
`test_diagnostics` so it accepts `v1_star_thresholds_artifact()` output.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field, fields
from typing import Optional

import numpy as np

from foreroute_ml.train.stars import (
    N_CUTS,
    SCHEMA_VERSION,
    V1_DIRECTION,
    V1_STAR_CUTS,
    V1_STAR_LEVELS,
    V1_STAR_METHOD,
    V1_STAR_QUANTILES,
    stars_for_probability,
)

# Locked 2026-12-20: 5★ = safest/easiest → 1★ = riskiest/hardest.
DIRECTION = V1_DIRECTION
LEVELS = V1_STAR_LEVELS


def _length_weighted_mean(p, lengths):
    w = np.asarray(lengths, dtype=float)
    return float(np.average(p, weights=w)) if w.sum() > 0 else float(np.mean(p))


AGGREGATORS = {
    "max": lambda p, lengths: float(np.max(p)),
    "mean": lambda p, lengths: float(np.mean(p)),
    "length_weighted_mean": _length_weighted_mean,
}


def _equal_mass_quantiles() -> list[float]:
    return [k / len(LEVELS) for k in range(1, len(LEVELS))]


def _quantile_cuts(p, quantiles=None) -> list:
    q = list(quantiles) if quantiles is not None else _equal_mass_quantiles()
    return [float(c) for c in np.quantile(np.asarray(p, dtype=float), q)]


def fit_pooled_quantile(route_probs, route_states=None, quantiles=None, **_):
    return {"cuts": _quantile_cuts(route_probs, quantiles=quantiles), "state_cuts": None}


def fit_per_state_quantile(route_probs, route_states, quantiles=None, **_):
    p, s = np.asarray(route_probs, dtype=float), np.asarray(route_states)
    return {
        "cuts": _quantile_cuts(p, quantiles=quantiles),
        "state_cuts": {st: _quantile_cuts(p[s == st], quantiles=quantiles) for st in sorted(set(s))},
    }


def fit_fixed_cutoffs(route_probs=None, route_states=None, cuts=None, **_):
    if cuts is None:
        raise ValueError("fixed_cutoffs needs explicit cuts")
    return {"cuts": [float(c) for c in cuts], "state_cuts": None}


def fit_tiered_v1(route_probs, route_states=None, **_):
    """Fit the locked NE v1 tiered quantile grid."""
    return fit_pooled_quantile(route_probs, route_states, quantiles=V1_STAR_QUANTILES)


FITTERS = {
    "pooled_quantile": fit_pooled_quantile,
    "per_state_quantile": fit_per_state_quantile,
    "fixed_cutoffs": fit_fixed_cutoffs,
    V1_STAR_METHOD: fit_tiered_v1,
}


def stars_for(p: float, cuts=V1_STAR_CUTS) -> float:
    """Map risk probability → stars under higher_stars_safer (delegates to stars.py)."""
    return stars_for_probability(p, cuts=cuts)


@dataclass
class StarThresholds:
    thresholds_version: str
    model_name: str
    model_version: str
    method: str
    cuts: list
    aggregator: str = "max"
    state_cuts: Optional[dict] = None
    cross_state_rule: Optional[str] = None  # per-state only: "segment_state"
    provisional: bool = True
    coverage_artifact: Optional[dict] = None  # {"path": ..., "sha256": ...}
    fit: dict = field(default_factory=dict)
    levels: tuple = LEVELS
    direction: str = DIRECTION
    schema_version: int = SCHEMA_VERSION

    def validate(self) -> "StarThresholds":
        if self.schema_version != SCHEMA_VERSION:
            raise ValueError(f"schema_version {self.schema_version} unsupported")
        if tuple(self.levels) != LEVELS:
            raise ValueError("levels must be 1..5 in 0.5 steps")
        if self.direction != DIRECTION:
            raise ValueError(f"direction must be {DIRECTION!r}")
        if self.method not in FITTERS:
            raise ValueError(f"unknown method {self.method}")
        if self.aggregator not in AGGREGATORS:
            raise ValueError(f"unknown aggregator {self.aggregator}")
        for name, cuts in [("cuts", self.cuts), *((f"state_cuts.{k}", v) for k, v in (self.state_cuts or {}).items())]:
            c = np.asarray(cuts, dtype=float)
            if len(c) != N_CUTS or not np.all(np.diff(c) > 0) or c.min() < 0 or c.max() > 1:
                raise ValueError(f"{name} must be {N_CUTS} strictly ascending probabilities")
        if self.state_cuts and self.cross_state_rule != "segment_state":
            raise ValueError("per-state cuts need cross_state_rule='segment_state'")
        return self

    def rate(self, segment_probs, segment_states=None, segment_lengths=None) -> float:
        p = np.asarray(segment_probs, dtype=float)
        if p.size == 0:
            raise ValueError("no segments")
        if not self.state_cuts:
            return stars_for(AGGREGATORS[self.aggregator](p, segment_lengths), self.cuts)
        if self.aggregator != "max":
            raise NotImplementedError("per-state cuts are defined for the max aggregator only (open with Q26)")
        # higher_stars_safer: riskiest segment is the minimum star value.
        states = segment_states if segment_states is not None else [None] * p.size
        return min(stars_for(pi, self.state_cuts.get(si, self.cuts)) for pi, si in zip(p, states))

    def to_json(self) -> str:
        d = asdict(self)
        d["levels"] = list(self.levels)
        return json.dumps(d, indent=2)

    @classmethod
    def from_json(cls, text: str) -> "StarThresholds":
        d = json.loads(text)
        d["levels"] = tuple(d.get("levels", LEVELS))
        d.setdefault("direction", DIRECTION)
        d.setdefault("schema_version", SCHEMA_VERSION)
        # Accept v1 artifact extras (e.g. test_diagnostics) without TypeError.
        allowed = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in d.items() if k in allowed}).validate()


def fit(method: str, route_probs, route_states=None, **kw) -> dict:
    return FITTERS[method](route_probs, route_states, **kw)


def share_table(route_probs, thresholds: StarThresholds, route_states=None) -> dict:
    """Share of routes per level (acceptance 7 / 11)."""
    states = route_states if route_states is not None else [None] * len(route_probs)
    stars = [thresholds.rate([p], [s]) for p, s in zip(route_probs, states)]
    vals, counts = np.unique(stars, return_counts=True)
    shares = dict(zip(vals.tolist(), (counts / counts.sum()).round(4).tolist()))
    return {lvl: shares.get(lvl, 0.0) for lvl in LEVELS}
