import pandas as pd

from foreroute_ml.funnel import DEDUP_KEYS, run


def _frame():
    local = pd.to_datetime(
        ["2022-06-01 12:00", "2022-06-01 12:00", "2025-12-31 23:00", "2020-12-31 12:00", "2023-01-01 00:00"]
    ).tz_localize("America/New_York")
    return pd.DataFrame(
        {
            "crash_id": ["a", "a", "b", "c", "d"],
            "crash_ts": local.tz_convert("UTC"),
            "local_ts": local,
            "lat": [44.0, 44.0, 44.1, 44.2, 44.3],
            "lon": [-70.0, -70.0, -70.1, -70.2, -70.3],
            "in_state_bbox": [True, True, True, True, True],
        }
    )


def test_funnel_steps_do_not_exclude_animals():
    out, steps = run("ME", _frame())
    names = [n for n, _ in steps]
    assert "exclude_animal_primary" not in names
    assert names == [
        "pr1_rows",
        "non_null_timestamp",
        "in_window_2021_2025_local",
        "non_null_coords",
        "in_state_bbox",
        "dedup_exact",
        "time_known",
    ]
    # dropped: exact dup of a, year 2020, and midnight date-only
    assert [n for n, r in steps] and dict(steps)["time_known"] == 2
    assert list(out["crash_id"]) == ["a", "b"]


def test_dedup_keys():
    assert DEDUP_KEYS == ["crash_id", "crash_ts", "lat", "lon"]
