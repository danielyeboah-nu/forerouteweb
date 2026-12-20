"""Canonical NE v1 Q26 star thresholds (tiered quantiles 10/30/60/85)."""
import json

from foreroute_ml.train.stars import (
    V1_STAR_CUTS,
    stars_for_probability,
    v1_star_thresholds_artifact,
    write_v1_star_thresholds,
)


def test_v1_star_boundaries():
    assert V1_STAR_CUTS == (0.0705, 0.1354, 0.2685, 0.4530)
    assert stars_for_probability(0.0) == 5
    assert stars_for_probability(0.0704999) == 5
    assert stars_for_probability(0.0705) == 4
    assert stars_for_probability(0.1353999) == 4
    assert stars_for_probability(0.1354) == 3
    assert stars_for_probability(0.2684999) == 3
    assert stars_for_probability(0.2685) == 2
    assert stars_for_probability(0.4529999) == 2
    assert stars_for_probability(0.4530) == 1
    assert stars_for_probability(1.0) == 1


def test_v1_artifact_roundtrip(tmp_path):
    path = write_v1_star_thresholds(tmp_path / "star_thresholds.json")
    payload = json.loads(path.read_text())
    assert payload == v1_star_thresholds_artifact()
    assert payload["method"] == "tiered_quantiles_10_30_60_85"
    assert payload["provisional"] is False
    assert payload["cuts"] == list(V1_STAR_CUTS)
