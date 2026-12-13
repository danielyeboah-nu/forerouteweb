"""Shared road-class spatial index (dataset build and serving import this)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from shapely.geometry import LineString, Point
from shapely.strtree import STRtree

from ..schema import ROAD_UNKNOWN
from .taxonomy import CLASS_RANK, LOOKUP_RADIUS_M, assert_known_class

# Equirectangular meters. One latitude origin is stored with the index so
# train and serve project segments identically.
M_PER_DEG_LAT = 111_320.0

SEGMENT_COLUMNS = ("lat1", "lon1", "lat2", "lon2", "road_type", "highway", "bridge", "tunnel")


def _project(lat, lon, lat0: float):
    lat_a = np.asarray(lat, dtype=float)
    lon_a = np.asarray(lon, dtype=float)
    x = lon_a * M_PER_DEG_LAT * np.cos(np.deg2rad(lat0))
    y = lat_a * M_PER_DEG_LAT
    return x, y


class RoadClassIndex:
    """Nearest mapped road within 25 m. Farther than that returns ``unknown``."""

    def __init__(self, segments: pd.DataFrame, lat0: float, threshold_m: float = LOOKUP_RADIUS_M):
        self.threshold_m = float(threshold_m)
        frame = segments.copy()
        if frame.empty:
            frame = pd.DataFrame(columns=list(SEGMENT_COLUMNS))
        for col in ("lat1", "lon1", "lat2", "lon2"):
            if col not in frame.columns:
                frame[col] = np.array([], dtype=float) if frame.empty else np.nan
        if "road_type" not in frame.columns:
            frame["road_type"] = []
        keep = frame["road_type"].isin(list(CLASS_RANK))
        frame = frame.loc[keep].reset_index(drop=True)
        self.lat0 = float(lat0 if np.isfinite(lat0) else 42.5)
        self.segments = frame
        self._types = frame["road_type"].astype(str).tolist()
        self._geoms: list[LineString] = []
        if len(frame):
            x1, y1 = _project(frame["lat1"], frame["lon1"], self.lat0)
            x2, y2 = _project(frame["lat2"], frame["lon2"], self.lat0)
            for a, b, c, d in zip(x1, y1, x2, y2):
                if not np.isfinite([a, b, c, d]).all() or (a == c and b == d):
                    # Degenerate segment. Park it far from the plane origin so it
                    # cannot win a 25 m query.
                    self._geoms.append(LineString([(1.0e7, 1.0e7), (1.0e7 + 1.0, 1.0e7)]))
                else:
                    self._geoms.append(LineString([(float(a), float(b)), (float(c), float(d))]))
            self._tree = STRtree(self._geoms)
        else:
            self._tree = None

    @classmethod
    def from_segments(cls, segments: pd.DataFrame, threshold_m: float = LOOKUP_RADIUS_M) -> "RoadClassIndex":
        if segments is None or len(segments) == 0:
            return cls(pd.DataFrame(columns=list(SEGMENT_COLUMNS)), lat0=42.5, threshold_m=threshold_m)
        lat0 = float(np.nanmean(np.concatenate([
            pd.to_numeric(segments["lat1"], errors="coerce").to_numpy(),
            pd.to_numeric(segments["lat2"], errors="coerce").to_numpy(),
        ])))
        return cls(segments, lat0=lat0, threshold_m=threshold_m)

    def save(self, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.segments.to_parquet(path, index=False)
        meta = {"lat0": self.lat0, "threshold_m": self.threshold_m, "schema": 1, "rows": int(len(self.segments))}
        path.with_suffix(".meta.json").write_text(json.dumps(meta))
        return path

    @classmethod
    def load(cls, path: str | Path) -> "RoadClassIndex":
        path = Path(path)
        frame = pd.read_parquet(path)
        meta_path = path.with_suffix(".meta.json")
        if meta_path.exists():
            meta = json.loads(meta_path.read_text())
            lat0 = float(meta["lat0"])
            threshold = float(meta.get("threshold_m", LOOKUP_RADIUS_M))
        else:
            lat0 = float(np.nanmean(frame[["lat1", "lat2"]].to_numpy())) if len(frame) else 42.5
            threshold = LOOKUP_RADIUS_M
        return cls(frame, lat0=lat0, threshold_m=threshold)

    def lookup(self, lat: float, lon: float) -> str:
        return str(self.lookup_many([lat], [lon])[0])

    def lookup_many(self, lat, lon) -> np.ndarray:
        lat_a = np.asarray(lat, dtype=float)
        lon_a = np.asarray(lon, dtype=float)
        out = np.array([ROAD_UNKNOWN] * len(lat_a), dtype=object)
        if self._tree is None or len(lat_a) == 0:
            return out
        xs, ys = _project(lat_a, lon_a, self.lat0)
        for i, (x, y) in enumerate(zip(xs, ys)):
            if not np.isfinite(x) or not np.isfinite(y):
                continue
            out[i] = self._lookup_xy(float(x), float(y))
        return out

    def _lookup_xy(self, x: float, y: float) -> str:
        point = Point(x, y)
        hits = self._tree.query(point, predicate="dwithin", distance=self.threshold_m)
        if hits is None or len(hits) == 0:
            return ROAD_UNKNOWN
        best_type = ROAD_UNKNOWN
        best_key = None
        for raw_i in np.atleast_1d(hits):
            idx = int(raw_i)
            dist = float(self._geoms[idx].distance(point))
            if dist > self.threshold_m + 1e-6:
                continue
            road_type = assert_known_class(self._types[idx])
            # Higher class wins; equal class keeps the nearer segment.
            key = (CLASS_RANK[road_type], -dist)
            if best_key is None or key > best_key:
                best_key = key
                best_type = road_type
        return best_type
