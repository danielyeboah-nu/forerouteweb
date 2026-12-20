"""Road-class attachment. The OSM index is shared with serving (CONTRACT §3.3 A)."""
from __future__ import annotations

from pathlib import Path
from typing import Protocol

import pandas as pd

from ..roads import RoadClassIndex, ShardedRoadIndex
from ..schema import ROAD_UNKNOWN

RoadIndex = RoadClassIndex | ShardedRoadIndex


class RoadClassEnricher(Protocol):
    name: str
    source: str

    def attach(self, df: pd.DataFrame) -> pd.DataFrame: ...


_ROAD_ALIASES = {
    "null": "stub",
    "none": "stub",
    "offline": "stub",
    "stub": "stub",
    "osm": "osm",
    "osm-geofabrik": "osm",
}


def normalize_road_source(name: str) -> str:
    key = str(name).strip().lower().replace("_", "-")
    if key not in _ROAD_ALIASES:
        raise ValueError(f"unknown road enricher {name!r} (expected osm|stub)")
    return _ROAD_ALIASES[key]


class NullRoadClassEnricher:
    """Offline stub. ``unknown`` is explicit — never a silent arterial default."""

    source = "stub (offline; road_type=unknown, no silent arterial default)"

    def __init__(self, name: str = "stub"):
        self.name = name

    def attach(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        out["road_type"] = ROAD_UNKNOWN
        out["road_class_source"] = self.name
        return out


class OsmRoadClassEnricher:
    """25 m lookup on the shared Geofabrik index."""

    name = "osm"
    source = (
        "OSM Geofabrik New England (ME MA CT VT RI NH); "
        "motorway/trunk→highway, primary/secondary→arterial, else residential; "
        "bridge/tunnel override; unknown beyond 25 m"
    )

    def __init__(self, index: RoadIndex | None = None, index_path: str | Path | None = None):
        if index is None:
            if not index_path:
                raise FileNotFoundError(
                    "OSM road index required (--road-index). Refusing to default road_type to arterial."
                )
            index = RoadClassIndex.load(index_path)
        self.index = index
        self.index_path = str(index_path) if index_path else None

    def attach(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        out["road_type"] = self.index.lookup_many(out["lat"], out["lon"])
        out["road_class_source"] = self.name
        return out


def get_road_enricher(
    name: str = "stub",
    *,
    index: RoadIndex | None = None,
    index_path: str | Path | None = None,
) -> RoadClassEnricher:
    kind = normalize_road_source(name)
    if kind == "stub":
        return NullRoadClassEnricher(name="stub")
    return OsmRoadClassEnricher(index=index, index_path=index_path)
