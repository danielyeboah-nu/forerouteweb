import pandas as pd

from foreroute_ml.negatives import synthesize_negatives


def test_negatives_stay_inside_temporal_split():
    local = pd.Timestamp("2023-06-01 12:00", tz="America/New_York")
    pos = pd.DataFrame(
        {
            "state": ["MA"] * 5,
            "lat": [42.3] * 5,
            "lon": [-71.1] * 5,
            "utc_ts": [local.tz_convert("UTC")] * 5,
            "local_ts": [local] * 5,
            "temporal_split": ["train"] * 5,
            "in_state_bbox": [True] * 5,
            "severity": ["O"] * 5,
            "animal_class": ["none"] * 5,
        }
    )
    # Collision set empty far away so synthesis succeeds.
    collision = pd.DataFrame(
        {
            "lat": [45.0],
            "lon": [-69.0],
            "utc_ts": [local.tz_convert("UTC")],
        }
    )
    neg = synthesize_negatives(pos, collision, ratio=2, seed=0)
    assert len(neg) == 10
    assert set(neg["temporal_split"]) == {"train"}
    assert (neg["label_all"] == 0).all()
