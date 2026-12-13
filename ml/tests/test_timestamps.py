import pandas as pd
import pytest

from foreroute_ml.states import LOCAL_AS_UTC, UTC, SPECS
from foreroute_ml.timestamps import (
    attach_times,
    corrected_utc,
    detect_ts_basis,
    to_local,
)


def test_local_as_utc_is_relabelled_not_shifted():
    ts = pd.Series(pd.to_datetime(["2021-01-01 17:31", "2021-07-01 17:31"], utc=True))
    loc = to_local(ts, LOCAL_AS_UTC)
    assert list(loc.dt.hour) == [17, 17]
    assert list(corrected_utc(ts, LOCAL_AS_UTC).dt.hour) == [22, 21]


def test_true_utc_converts():
    ts = pd.Series(pd.to_datetime(["2026-08-02 06:00"], utc=True))
    assert to_local(ts, UTC).dt.hour.iloc[0] == 2


def test_dst_edges_do_not_drop_rows():
    ts = pd.Series(pd.to_datetime(["2024-03-10 02:30", "2024-11-03 01:30"], utc=True))
    assert to_local(ts, LOCAL_AS_UTC).notna().all()


def test_detect_zero_offset_is_local_as_utc():
    ts = pd.Series(pd.to_datetime(["2021-01-01 17:31", "2021-07-01 17:31"] * 60, utc=True))
    raw = pd.DataFrame({"CRASH_TIME_2": ["5:31 PM", "5:31 PM"] * 60})
    assert detect_ts_basis("MA", ts, raw) == LOCAL_AS_UTC


def test_detect_dst_offset_is_true_utc():
    # 17:00 local: 22:00 UTC in January, 21:00 UTC in July
    ts = pd.Series(
        pd.to_datetime(["2021-01-15 22:00"] * 80 + ["2021-07-15 21:00"] * 80, utc=True)
    )
    raw = pd.DataFrame({"CRASH_TIME_2": ["5:00 PM"] * 160})
    assert detect_ts_basis("MA", ts, raw) == UTC


def test_crash_ts_local_column_short_circuits_detection():
    ts = pd.Series(pd.to_datetime(["2021-01-01 17:31"] * 10, utc=True))
    raw = pd.DataFrame({"CRASH_TIME_2": ["5:31 PM"] * 10})
    # Without the column this would be LOCAL_AS_UTC; the column means already corrected.
    assert detect_ts_basis("MA", ts, raw, has_crash_ts_local=True) == UTC


def test_attach_times_does_not_double_correct():
    local_wall = pd.to_datetime(["2021-01-01 17:31", "2021-07-01 17:31"])
    uncorrected = pd.Series(local_wall.tz_localize("UTC"))
    local = to_local(uncorrected, LOCAL_AS_UTC)
    fixed_utc = local.dt.tz_convert("UTC")
    df = pd.DataFrame({"crash_ts": fixed_utc, "crash_ts_local": local})
    raw = pd.DataFrame({"CRASH_TIME_2": ["5:31 PM", "5:31 PM"]})
    out = attach_times(df, "MA", raw)
    assert out.attrs["ts_basis"] == UTC
    assert list(out["local_ts"].dt.hour) == [17, 17]
    assert list(out["utc_ts"]) == list(fixed_utc)


def test_vt_daynight_detects_local_and_utc():
    # Jun 15, hours 7 and 8 labelled as Day → local clock
    hours = list(range(24)) * 10
    days = pd.to_datetime(["2021-06-15"] * len(hours)) + pd.to_timedelta(hours, unit="h")
    ts = pd.Series(days.tz_localize("UTC"))
    daynight = pd.Series(["Day" if 7 <= h <= 18 else "Night" for h in hours])
    raw = pd.DataFrame({"DayNight": daynight})
    assert detect_ts_basis("VT", ts, raw) == LOCAL_AS_UTC
    shifted = ts + pd.Timedelta(hours=4)  # 07-08 local becomes 11-12 UTC; labelled 07-08 is still night
    assert detect_ts_basis("VT", shifted, raw) == UTC
