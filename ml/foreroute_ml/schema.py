"""Shared wire-contract names (CONTRACT.md §3)."""

WIRE_FEATURES = (
    "temperature",
    "precipitation_type",
    "precipitation_intensity",
    "wind_speed",
    "visibility",
    "humidity",
    "dew_point",
    "road_type",
    "segment_distance_m",
    "lat",
    "lon",
    "hour_of_day",
    "day_of_week",
    "month",
    "prior_year_crash_count",
)

WEATHER_FEATURES = WIRE_FEATURES[:7]

# CONTRACT.md §3 wire enum (fog is not a precip type; visibility covers it).
PRECIP_TYPES = ("none", "rain", "snow", "sleet", "freezingRain")

ROAD_TYPES = ("highway", "arterial", "residential", "bridge", "tunnel")
ROAD_UNKNOWN = "unknown"

# Road index includes NH so border lookups work. Scoring coverage still excludes NH.
ROAD_INDEX_STATES = ("ME", "MA", "CT", "VT", "RI", "NH")

MODEL_STATES = ("ME", "MA", "CT", "VT", "RI")
