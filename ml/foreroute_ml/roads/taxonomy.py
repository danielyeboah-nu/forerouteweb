"""OSM highway / bridge / tunnel tags → CONTRACT.md road classes."""
from __future__ import annotations

from ..schema import ROAD_TYPES, ROAD_UNKNOWN

# Functional class. bridge/tunnel override this on the same way.
_HIGHWAY_CLASS = {
    "motorway": "highway",
    "motorway_link": "highway",
    "trunk": "highway",
    "trunk_link": "highway",
    "primary": "arterial",
    "primary_link": "arterial",
    "secondary": "arterial",
    "secondary_link": "arterial",
    "tertiary": "residential",
    "tertiary_link": "residential",
    "unclassified": "residential",
    "residential": "residential",
    "living_street": "residential",
    "service": "residential",
    "road": "residential",
}

# Structure outranks functional class so a bridge inside 25 m is not dropped
# in favor of a parallel highway. Ties break toward the nearer segment.
CLASS_RANK = {
    "tunnel": 5,
    "bridge": 4,
    "highway": 3,
    "arterial": 2,
    "residential": 1,
}

_BRIDGE_YES = {"yes", "true", "1", "viaduct", "aqueduct", "movable", "boardwalk", "cantilever", "covered"}
_TUNNEL_YES = {"yes", "true", "1", "building_passage", "culvert"}

LOOKUP_RADIUS_M = 25.0


def _truthy(value, yes: set[str]) -> bool:
    if value is None or (isinstance(value, float) and value != value):
        return False
    return str(value).strip().lower() in yes


def classify_tags(highway, bridge=None, tunnel=None) -> str | None:
    """Return a contract class, or None when the way is not a mapped road.

    Footways and missing highway tags are dropped. They are never stored as
    ``arterial``. ``ROAD_UNKNOWN`` is reserved for the >25 m lookup miss.
    """
    if highway is None:
        return None
    base = _HIGHWAY_CLASS.get(str(highway).strip().lower())
    if base is None:
        return None
    if _truthy(tunnel, _TUNNEL_YES):
        return "tunnel"
    if _truthy(bridge, _BRIDGE_YES):
        return "bridge"
    return base


def assert_known_class(road_type: str) -> str:
    if road_type not in ROAD_TYPES and road_type != ROAD_UNKNOWN:
        raise ValueError(f"road class {road_type!r} is outside the contract")
    return road_type
