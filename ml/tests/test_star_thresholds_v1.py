"""Canonical NE v1 Q26 star thresholds (9 half-star levels, higher_stars_safer)."""
import json

import numpy as np

from foreroute_ml.calibration import DIRECTION, LEVELS, StarThresholds, stars_for
from foreroute_ml.train.stars import (
    N_CUTS,
    SCHEMA_VERSION,
    V1_STAR_CUTS,
    V1_STAR_LEVELS,
    V1_STAR_METHOD,
    V1_STAR_QUANTILES,
    fit_v1_star_cuts,
    stars_for_probability,
    v1_star_thresholds_artifact,
    write_v1_star_thresholds,
)


def test_v1_levels_and_cuts_shape():
    assert V1_STAR_LEVELS == (1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0)
    assert LEVELS == V1_STAR_LEVELS
    assert DIRECTION == "higher_stars_safer"
    assert SCHEMA_VERSION == 1
    assert len(V1_STAR_CUTS) == N_CUTS == 8
    assert len(V1_STAR_QUANTILES) == 8
    assert V1_STAR_CUTS == (0.0705, 0.1053, 0.1354, 0.1822, 0.2418, 0.3111, 0.3967, 0.5121)
    assert np.all(np.diff(V1_STAR_CUTS) > 0)


def test_v1_star_boundaries():
    assert stars_for_probability(0.0) == 5.0
    assert stars_for_probability(0.0704999) == 5.0
    assert stars_for_probability(0.0705) == 4.5
    assert stars_for_probability(0.1052999) == 4.5
    assert stars_for_probability(0.1053) == 4.0
    assert stars_for_probability(0.1354) == 3.5
    assert stars_for_probability(0.1822) == 3.0
    assert stars_for_probability(0.2418) == 2.5
    assert stars_for_probability(0.3111) == 2.0
    assert stars_for_probability(0.3967) == 1.5
    assert stars_for_probability(0.5121) == 1.0
    assert stars_for_probability(1.0) == 1.0
    assert stars_for(0.0705) == 4.5
    assert stars_for(1.0) == 1.0


def test_higher_p_never_raises_stars():
    grid = np.linspace(0, 1, 5001)
    stars = [stars_for_probability(p) for p in grid]
    assert all(b <= a for a, b in zip(stars, stars[1:]))
    assert set(stars) == set(V1_STAR_LEVELS)


def test_fit_v1_star_cuts_matches_quantiles():
    rng = np.random.default_rng(0)
    p = rng.beta(2, 5, 20_000)
    cuts = fit_v1_star_cuts(p)
    expected = tuple(float(c) for c in np.quantile(p, list(V1_STAR_QUANTILES)))
    assert cuts == expected


def test_v1_artifact_roundtrip(tmp_path):
    path = write_v1_star_thresholds(tmp_path / "star_thresholds.json")
    payload = json.loads(path.read_text())
    assert payload == v1_star_thresholds_artifact()
    assert payload["method"] == V1_STAR_METHOD
    assert payload["direction"] == "higher_stars_safer"
    assert payload["schema_version"] == 1
    assert payload["provisional"] is False
    assert payload["levels"] == list(V1_STAR_LEVELS)
    assert payload["cuts"] == list(V1_STAR_CUTS)
    assert "test_diagnostics" in payload
    loaded = StarThresholds.from_json(path.read_text())
    assert loaded.cuts == list(V1_STAR_CUTS)
    assert loaded.direction == DIRECTION
