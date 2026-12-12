"""Small unit tests for New England crash timestamp and wildlife mapping."""

from __future__ import annotations

import pandas as pd

from new_england_sources import (
    _local_wall_as_utc_to_true_utc,
    normalize_ma,
    normalize_ri,
    normalize_vt,
)


def test_local_wall_to_utc_winter_and_summer():
    # Wall times incorrectly labeled UTC.
    wall = pd.Series(
        pd.to_datetime(
            ["2024-01-15 15:00:00", "2024-07-15 15:00:00"],
            utc=True,
        )
    )
    utc = _local_wall_as_utc_to_true_utc(wall)
    assert str(utc.dt.tz) == "UTC"
    # January EST = UTC-5 → 20:00Z; July EDT = UTC-4 → 19:00Z
    assert utc.iloc[0] == pd.Timestamp("2024-01-15 20:00:00+00:00")
    assert utc.iloc[1] == pd.Timestamp("2024-07-15 19:00:00+00:00")


def test_dst_ambiguous_and_nonexistent():
    ambiguous = pd.Series(pd.to_datetime(["2023-11-05 01:30:00"], utc=True))
    nonexistent = pd.Series(pd.to_datetime(["2023-03-12 02:30:00"], utc=True))
    amb_utc = _local_wall_as_utc_to_true_utc(ambiguous)
    non_utc = _local_wall_as_utc_to_true_utc(nonexistent)
    # ambiguous=True → DST (-04:00) → 05:30Z
    assert amb_utc.iloc[0] == pd.Timestamp("2023-11-05 05:30:00+00:00")
    # nonexistent shift_forward → 03:00 EDT → 07:00Z
    assert non_utc.iloc[0] == pd.Timestamp("2023-03-12 07:00:00+00:00")


def test_ma_wildlife_first_harmful_only():
    df = pd.DataFrame(
        {
            "LAT": [42.3, 42.3, 42.3],
            "LON": [-71.1, -71.1, -71.1],
            "_geom_y": [None, None, None],
            "_geom_x": [None, None, None],
            "FIRST_HRMF_EVENT_DESCR": [
                "Collision with animal - deer",
                "Collision with motor vehicle in traffic",
                "Collision with curb",
            ],
            "MOST_HRMFL_EVT_CL": [
                "V1:(Collision with animal - deer)",
                "V1:(Collision with motor vehicle in traffic) / V2:(Collision with animal - deer)",
                "V1:(Collision with guardrail)",
            ],
            "NON_MTRST_TYPE_CL": [None, None, None],
            "MAX_INJR_SVRTY_CL": ["O", "O", "O"],
            "CRASH_SEVERITY_DESCR": [None, None, None],
            "CRASH_NUMB": ["1", "2", "3"],
            "OBJECTID": [1, 2, 3],
            # Local wall 15:00 labeled as UTC epoch ms
            "CRASH_DATETIME": [
                pd.Timestamp("2024-06-01 15:00:00").timestamp() * 1000,
                pd.Timestamp("2024-06-01 15:00:00").timestamp() * 1000,
                pd.Timestamp("2024-06-01 15:00:00").timestamp() * 1000,
            ],
        }
    )
    out = normalize_ma(df)
    assert list(out["wildlife"]) == [True, False, False]
    # 15:00 America/New_York in June → 19:00 UTC
    assert out["crash_ts"].iloc[0] == pd.Timestamp("2024-06-01 19:00:00+00:00")
    assert out["crash_ts_local"].iloc[0].hour == 15


def test_vt_wildlife_excludes_domestic():
    df = pd.DataFrame(
        {
            "LATITUDE": [44.0, 44.0, 44.0, 44.0],
            "LONGITUDE": [-72.5, -72.5, -72.5, -72.5],
            "_geom_y": [None] * 4,
            "_geom_x": [None] * 4,
            "Involving": ["None"] * 4,
            "InjuryType": ["Property Damage Only"] * 4,
            "Animal": ["Deer", "Domestic", "None/Other", "Moose"],
            "REPORTNUMBER": ["a", "b", "c", "d"],
            "OBJECTID": [1, 2, 3, 4],
            "ACCIDENTDATE": [pd.Timestamp("2024-06-01 16:00:00").timestamp() * 1000] * 4,
        }
    )
    out = normalize_vt(df)
    assert list(out["wildlife"]) == [True, False, False, True]
    assert out["crash_ts"].iloc[0] == pd.Timestamp("2024-06-01 20:00:00+00:00")


def test_ri_wildlife_null_and_local_to_utc():
    df = pd.DataFrame(
        {
            "Latitude": [41.8],
            "Longitude": [-71.4],
            "_geom_y": [None],
            "_geom_x": [None],
            "Pedestrian_Involved_Crash": ["N"],
            "Bicycle_Involved_Crash": ["N"],
            "Crash_Type": ["O"],
            "Crash_Severity": [None],
            "CrashReportID_Text": ["r1"],
            "CrashReportId": [1],
            "OBJECTID": [1],
            "CrashDate": ["2024-01-10"],
            "CrashTime": ["3:00 PM"],
            "ReportDate": [None],
        }
    )
    out = normalize_ri(df)
    assert pd.isna(out["wildlife"].iloc[0])
    # 15:00 EST → 20:00 UTC
    assert out["crash_ts"].iloc[0] == pd.Timestamp("2024-01-10 20:00:00+00:00")
    assert out["crash_ts_local"].iloc[0].hour == 15


if __name__ == "__main__":
    test_local_wall_to_utc_winter_and_summer()
    test_dst_ambiguous_and_nonexistent()
    test_ma_wildlife_first_harmful_only()
    test_vt_wildlife_excludes_domestic()
    test_ri_wildlife_null_and_local_to_utc()
    print("ok")
