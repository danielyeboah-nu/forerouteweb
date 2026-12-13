"""Detection against the PR #3 corrected snapshot, skipped if Parquet is not present."""
from pathlib import Path

import pytest

from foreroute_ml.config import DATA_DIR, STATES
from foreroute_ml.funnel import load_state_frame
from foreroute_ml.states import UTC

pytestmark = pytest.mark.skipif(
    not (DATA_DIR / "normalized" / "me_crashes.parquet").exists()
    or (DATA_DIR / "normalized" / "me_crashes.parquet").read_bytes()[:40].startswith(
        b"version https://git-lfs"
    ),
    reason="NE Parquet not pulled",
)


@pytest.mark.parametrize("state", STATES)
def test_pr3_snapshot_has_crash_ts_local_and_utc_basis(state):
    df = load_state_frame(state)
    assert "crash_ts_local" in df.columns
    assert df.attrs["ts_basis"] == UTC
    assert df["local_ts"].notna().any()
    assert df["utc_ts"].dt.tz is not None
