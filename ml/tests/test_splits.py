"""Temporal and spatial-block split leakage checks (ML-5)."""
import pandas as pd

from foreroute_ml.splits import assign_splits, leakage_report, spatial_block_id


def _frame():
    # Two blocks, spanning train and test years.
    rows = []
    for year, month in [(2023, 6), (2024, 6), (2025, 6)]:
        for lat, lon, state in [(42.30, -71.10, "MA"), (42.80, -71.10, "MA"), (44.0, -70.0, "ME")]:
            local = pd.Timestamp(year=year, month=month, day=15, hour=12, tz="America/New_York")
            rows.append(
                {
                    "state": state,
                    "lat": lat,
                    "lon": lon,
                    "local_ts": local,
                    "utc_ts": local.tz_convert("UTC"),
                    "crash_id": f"{state}-{year}-{lat}",
                }
            )
    return pd.DataFrame(rows)


def test_spatial_blocks_stable():
    # 0.05° blocks: 42.30 and 42.31 share a block; 42.80 does not.
    assert spatial_block_id([42.31], [-71.10]).iloc[0] == spatial_block_id([42.30], [-71.10]).iloc[0]
    assert spatial_block_id([42.80], [-71.10]).iloc[0] != spatial_block_id([42.30], [-71.10]).iloc[0]


def test_no_shared_blocks_between_headline_train_and_test():
    df = assign_splits(_frame())
    report = leakage_report(df)
    assert report["spatial_leakage"] is False
    assert report["n_shared_spatial_blocks"] == 0
    assert report["temporal_ok"] is True
    train_blocks = set(df.loc[df["split"] == "train", "spatial_block"])
    test_blocks = set(df.loc[df["split"] == "test", "spatial_block"])
    assert train_blocks.isdisjoint(test_blocks)


def test_temporal_boundaries():
    df = assign_splits(_frame())
    train = df[df["temporal_split"] == "train"]
    test = df[df["temporal_split"] == "test"]
    assert train["local_ts"].dt.year.max() == 2024
    assert set(test["local_ts"].dt.year) == {2025}
    # Early 2022 before Apr 1 is excluded from train samples.
    early = pd.DataFrame(
        [
            {
                "state": "MA",
                "lat": 42.3,
                "lon": -71.1,
                "local_ts": pd.Timestamp("2022-02-01 12:00", tz="America/New_York"),
                "utc_ts": pd.Timestamp("2022-02-01 17:00", tz="UTC"),
                "crash_id": "early",
            }
        ]
    )
    out = assign_splits(early)
    assert out["temporal_split"].iloc[0] == "exclude"


def test_fixed_seed_reproducible():
    a = assign_splits(_frame())
    b = assign_splits(_frame())
    assert list(a["spatial_fold"]) == list(b["spatial_fold"])
    assert list(a["split"]) == list(b["split"])
