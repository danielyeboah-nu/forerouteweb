"""Re-export the wire contract for training imports."""

from ..schema import MODEL_STATES, PRECIP_TYPES, ROAD_TYPES, ROAD_UNKNOWN, WEATHER_FEATURES, WIRE_FEATURES

__all__ = [
    "MODEL_STATES",
    "PRECIP_TYPES",
    "ROAD_TYPES",
    "ROAD_UNKNOWN",
    "WEATHER_FEATURES",
    "WIRE_FEATURES",
]
