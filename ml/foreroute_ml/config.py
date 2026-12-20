import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("FOREROUTE_NE_DATA", ROOT / "data" / "new_england"))
AUDIT_DIR = ROOT / "audit"
GENERATED_DIR = Path(os.environ.get("FOREROUTE_NE_GENERATED", ROOT / "generated"))

STATES = ("ME", "MA", "CT", "VT", "RI")
LOCAL_TZ = "America/New_York"
WINDOW = ("2021-01-01", "2025-12-31")  # inclusive, local calendar dates

# History lag L (days) for prior_year_crash_count; training samples need a full window.
REPORTING_LAG_DAYS = 90
HISTORY_DAYS = 365
TRAIN_SAMPLE_START = "2022-04-01"  # WINDOW start + L
TRAIN_SAMPLE_END = "2024-12-31"
TEST_YEAR = 2025

# Cell grid for prior_year_crash_count (~111 m × ~79 m at 45°N).
CRASH_CELL_DEG = 0.001
CRASH_CELL_RADIUS = 1  # 3×3 neighborhood

# Spatial-block holdout (~5.5 × 3.9 km).
SPATIAL_BLOCK_DEG = 0.05
SPATIAL_FOLDS = 5
SPATIAL_SEED = 42
SPATIAL_HOLDOUT_FOLD = 0

NEGATIVE_RATIO = 3
NEGATIVE_JITTER_DEG = 0.0005
NEGATIVE_COLLISION_M = 150.0
NEGATIVE_COLLISION_HOURS = 2.0
# Jittered negatives are projected onto the nearest mapped OSM segment within this radius (else redrawn).
NEGATIVE_SNAP_MAX_M = 150.0
DEFAULT_SEED = 42

# Row counts PR #1 states in ml/data/new_england/README.md (commit e841c8c).
PR1_CLAIMED_ROWS = {"ME": 362_452, "MA": 771_884, "CT": 1_227_614, "VT": 183_115, "RI": 148_459}
PR1_CLAIMED_TOTAL = 2_693_524
PR1_COMMIT = "e841c8c48c9891cc400239fc4b1ac117b73e7b66"
# PR #3 corrected crash_ts to true UTC and added crash_ts_local.
PR3_COMMIT = "d54d125e199e08b141bdce59414c61843e67e65c"
