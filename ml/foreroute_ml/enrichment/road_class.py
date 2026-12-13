"""Road-class attachment. OSM index is the proposed bulk source (CONTRACT §3.3 A)."""
from __future__ import annotations

from typing import Protocol

import pandas as pd

ROAD_TYPES = ("highway", "arterial", "residential", "bridge", "tunnel", "unknown")


class RoadClassEnricher(Protocol):
    name: str
    source: str

    def attach(self, df: pd.DataFrame) -> pd.DataFrame: ...


class NullRoadClassEnricher:
    """Offline placeholder: road_type=unknown until an OSM index is wired."""

    name = "null"
    source = (
        "none (offline placeholder; proposed bulk source = OSM Geofabrik New England "
        "extract mapped via highway=* → 5-class taxonomy, CONTRACT §3.3 A)"
    )

    def attach(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        out["road_type"] = "unknown"
        out["road_class_source"] = self.name
        return out


class OsmRoadClassEnricher:
    """Stub for an OSM-derived road index shared with serving."""

    name = "osm_geofabrik"
    source = "OSM Geofabrik New England extract; motorway/trunk→highway; primary/secondary→arterial; else residential; bridge/tunnel overrides"

    def __init__(self, index_path: str | None = None):
        self.index_path = index_path

    def attach(self, df: pd.DataFrame) -> pd.DataFrame:
        raise NotImplementedError(
            "OSM road-class index is not bundled; use NullRoadClassEnricher for offline builds"
        )


def get_road_enricher(name: str = "null") -> RoadClassEnricher:
    if name in ("null", "offline", "none"):
        return NullRoadClassEnricher()
    if name in ("osm", "osm_geofabrik"):
        return OsmRoadClassEnricher()
    raise ValueError(f"unknown road enricher {name!r}")
