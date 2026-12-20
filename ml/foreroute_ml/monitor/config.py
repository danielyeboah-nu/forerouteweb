"""NE drift-monitoring constants (FR-8 / ML-10)."""
from __future__ import annotations

from ..config import STATES
from ..schema import WIRE_FEATURES
from ..train.features import USE_HISTORY_V1
from ..train.stars import V1_STAR_CUTS, V1_STAR_LEVELS

# Retrain when PSI exceeds this on any *active* wire feature or output probability.
PSI_THRESHOLD_DEFAULT = 0.25

# Reference = training split; current = holdout / production window.
REFERENCE_SPLIT = "train"
CURRENT_SPLIT_DEFAULT = "test"

OUTPUT_PROBA_COL = "prediction_proba"
OUTPUT_LABEL_COL = "prediction"
TARGET_COL = "label"

CATEGORICAL_WIRE = ("precipitation_type", "road_type")
NUMERIC_WIRE = tuple(c for c in WIRE_FEATURES if c not in CATEGORICAL_WIRE)

# Wire columns the v1 model ignores (still on the 15-column payload).
WIRE_IGNORED_V1 = () if USE_HISTORY_V1 else ("prior_year_crash_count",)

ACTIVE_WIRE_FEATURES = tuple(c for c in WIRE_FEATURES if c not in WIRE_IGNORED_V1)
ACTIVE_NUMERIC = tuple(c for c in ACTIVE_WIRE_FEATURES if c not in CATEGORICAL_WIRE)
ACTIVE_CATEGORICAL = tuple(c for c in ACTIVE_WIRE_FEATURES if c in CATEGORICAL_WIRE)

# Binary decision threshold for the Evidently classification report only.
CLASSIFICATION_THRESHOLD = 0.5

# Q26 locked 9 half-star levels (5.0 safest → 1.0 riskiest).
STAR_CUTS = V1_STAR_CUTS
STAR_LEVELS = V1_STAR_LEVELS

MODEL_STATES = STATES
REGISTRY_NAME = "ForeRoute-NERisk"

PSI_BINS = 10
PSI_EPS = 1e-6
