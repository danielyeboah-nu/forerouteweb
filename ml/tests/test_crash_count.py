"""Leakage-safe prior_year_crash_count tests (acceptance 5)."""
import numpy as np
import pandas as pd
import pytest

from foreroute_ml.config import HISTORY_DAYS, REPORTING_LAG_DAYS
from foreroute_ml.crash_count import (
    assert_no_temporal_leakage,
    build_crash_index,
    prior_year_crash_count,
)


def _crashes():
    # Three crashes in the same 0.001° cell neighborhood.
    rows = [
        # t0
        {"lat": 42.3600, "lon": -71.0600, "utc_ts": "2023-06-01 12:00:00+00:00"},
        # 100 days before sample → inside [t-L-365, t-L) when sample is ~190d later
        {"lat": 42.3601, "lon": -71.0601, "utc_ts": "2023-01-01 12:00:00+00:00"},
        # after sample → must never count
        {"lat": 42.3600, "lon": -71.0600, "utc_ts": "2024-01-01 12:00:00+00:00"},
        # far away spatially
        {"lat": 44.0000, "lon": -70.0000, "utc_ts": "2023-01-01 12:00:00+00:00"},
    ]
    df = pd.DataFrame(rows)
    df["utc_ts"] = pd.to_datetime(df["utc_ts"], utc=True)
    return df


def test_counts_only_strictly_before_lag_window():
    crashes = _crashes()
    # Sample at 2023-06-01; L=90 → window end 2023-03-03, start 2022-03-03.
    # Only the Jan 1 nearby crash is in-window.
    samples = pd.DataFrame(
        {
            "lat": [42.3600],
            "lon": [-71.0600],
            "utc_ts": pd.to_datetime(["2023-06-01 12:00:00+00:00"], utc=True),
        }
    )
    counts = prior_year_crash_count(samples, crashes)
    assert counts.tolist() == [1]


def test_sample_does_not_count_itself():
    crashes = _crashes()
    samples = crashes.iloc[[0]].copy()
    counts = prior_year_crash_count(samples, crashes)
    # Own event is at t, window ends at t-L, so own crash is excluded.
    assert counts[0] == 1  # only the earlier nearby crash
    assert_no_temporal_leakage(samples, crashes, counts)


def test_zero_leakage_into_lag_gap():
    """Crashes in [t−L, t) must not contribute; assertion catches a leaky window."""
    sample_t = pd.Timestamp("2023-06-01 12:00:00+00:00")
    lag_end = sample_t - pd.Timedelta(days=REPORTING_LAG_DAYS)
    in_gap = lag_end + pd.Timedelta(days=1)
    crashes = pd.DataFrame(
        {
            "lat": [42.36, 42.36],
            "lon": [-71.06, -71.06],
            "utc_ts": pd.to_datetime(
                [in_gap, lag_end - pd.Timedelta(days=10)], utc=True
            ),
        }
    )
    samples = pd.DataFrame(
        {"lat": [42.36], "lon": [-71.06], "utc_ts": pd.to_datetime([sample_t], utc=True)}
    )
    counts = prior_year_crash_count(samples, crashes)
    assert counts.tolist() == [1]
    assert_no_temporal_leakage(samples, crashes, counts)

    # A [start, t) window would incorrectly include the lag-gap crash (count=2
    # vs legal brute=1). The assertion fails the brute recount first.
    leaky_counts = np.array([2], dtype=np.int32)
    with pytest.raises(AssertionError, match="!= brute"):
        assert_no_temporal_leakage(samples, crashes, leaky_counts)


def test_index_roundtrip_matches_direct():
    crashes = _crashes()
    samples = crashes.iloc[[0]].copy()
    index = build_crash_index(crashes)
    assert prior_year_crash_count(samples, index).tolist() == prior_year_crash_count(
        samples, crashes
    ).tolist()


def test_history_horizon():
    sample_t = pd.Timestamp("2024-01-01 00:00:00+00:00")
    end = sample_t - pd.Timedelta(days=REPORTING_LAG_DAYS)
    start = end - pd.Timedelta(days=HISTORY_DAYS)
    crashes = pd.DataFrame(
        {
            "lat": [42.36, 42.36, 42.36],
            "lon": [-71.06, -71.06, -71.06],
            "utc_ts": pd.to_datetime(
                [
                    start - pd.Timedelta(days=1),  # too old
                    start + pd.Timedelta(days=1),  # in window
                    end - pd.Timedelta(seconds=1),  # in window
                ],
                utc=True,
            ),
        }
    )
    samples = pd.DataFrame(
        {"lat": [42.36], "lon": [-71.06], "utc_ts": pd.to_datetime([sample_t], utc=True)}
    )
    assert prior_year_crash_count(samples, crashes).tolist() == [2]
