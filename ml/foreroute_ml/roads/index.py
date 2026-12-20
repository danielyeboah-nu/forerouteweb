"""Shared road-class spatial index (dataset build and serving import this)."""
from __future__ import annotations

import gc
import json
from pathlib import Path

import numpy as np
import pandas as pd
import shapely
from shapely.strtree import STRtree

from ..schema import ROAD_UNKNOWN
from .taxonomy import CLASS_RANK, LOOKUP_RADIUS_M, assert_known_class

# Equirectangular meters. One latitude origin is stored with each index (or
# shard) so train and serve project segments identically.
M_PER_DEG_LAT = 111_320.0

SEGMENT_COLUMNS = ("lat1", "lon1", "lat2", "lon2", "road_type", "highway", "bridge", "tunnel")
_TYPES = np.array(sorted(CLASS_RANK, key=CLASS_RANK.get))
_RANKS = np.array([CLASS_RANK[t] for t in _TYPES])


def _project(lat, lon, lat0: float):
    lat_a = np.asarray(lat, dtype=float)
    lon_a = np.asarray(lon, dtype=float)
    return lon_a * M_PER_DEG_LAT * np.cos(np.deg2rad(lat0)), lat_a * M_PER_DEG_LAT


def _unproject(x, y, lat0: float):
    return np.asarray(y) / M_PER_DEG_LAT, np.asarray(x) / (M_PER_DEG_LAT * np.cos(np.deg2rad(lat0)))


class RoadClassIndex:
    """Nearest mapped road within 25 m. Farther than that returns unknown."""

    def __init__(self, segments: pd.DataFrame, lat0: float, threshold_m: float = LOOKUP_RADIUS_M):
        self.threshold_m = float(threshold_m)
        frame = segments if len(segments) else pd.DataFrame(columns=list(SEGMENT_COLUMNS))
        frame = frame.loc[frame["road_type"].isin(list(CLASS_RANK))].reset_index(drop=True)
        self.lat0 = float(lat0 if np.isfinite(lat0) else 42.5)
        self.segments = frame
        x1, y1 = _project(frame["lat1"], frame["lon1"], self.lat0)
        x2, y2 = _project(frame["lat2"], frame["lon2"], self.lat0)
        ok = np.isfinite(np.c_[x1, y1, x2, y2]).all(axis=1) & ~((x1 == x2) & (y1 == y2))
        self._code = pd.Categorical(frame["road_type"].astype(str), categories=_TYPES).codes[ok].astype(np.int8)
        coords = np.stack([np.c_[x1[ok], y1[ok]], np.c_[x2[ok], y2[ok]]], axis=1)
        self._geoms = shapely.linestrings(coords) if len(coords) else np.array([], dtype=object)
        self._tree = STRtree(self._geoms) if len(self._geoms) else None

    @classmethod
    def from_segments(cls, segments: pd.DataFrame, threshold_m: float = LOOKUP_RADIUS_M) -> "RoadClassIndex":
        if segments is None or len(segments) == 0:
            return cls(pd.DataFrame(columns=list(SEGMENT_COLUMNS)), lat0=42.5, threshold_m=threshold_m)
        lat0 = float(np.nanmean(np.concatenate([
            pd.to_numeric(segments["lat1"], errors="coerce").to_numpy(),
            pd.to_numeric(segments["lat2"], errors="coerce").to_numpy(),
        ])))
        return cls(segments, lat0=lat0, threshold_m=threshold_m)

    def bbox(self) -> list[float]:
        s = self.segments
        if not len(s):
            return [float("nan")] * 4
        lats = np.r_[s["lat1"].to_numpy(float), s["lat2"].to_numpy(float)]
        lons = np.r_[s["lon1"].to_numpy(float), s["lon2"].to_numpy(float)]
        return [float(np.nanmin(lats)), float(np.nanmin(lons)), float(np.nanmax(lats)), float(np.nanmax(lons))]

    def save(self, path: str | Path, **extra) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.segments.to_parquet(path, index=False)
        meta = {"lat0": self.lat0, "threshold_m": self.threshold_m, "schema": 2, "rows": int(len(self.segments)), "bbox": self.bbox(), **extra}
        path.with_suffix(".meta.json").write_text(json.dumps(meta))
        return path

    @classmethod
    def load(cls, path: str | Path) -> "RoadClassIndex | ShardedRoadIndex":
        path = Path(path)
        if path.is_dir():
            return ShardedRoadIndex(path)
        frame = pd.read_parquet(path)
        meta_path = path.with_suffix(".meta.json")
        if meta_path.exists():
            meta = json.loads(meta_path.read_text())
            lat0, threshold = float(meta["lat0"]), float(meta.get("threshold_m", LOOKUP_RADIUS_M))
        else:
            lat0 = float(np.nanmean(frame[["lat1", "lat2"]].to_numpy())) if len(frame) else 42.5
            threshold = LOOKUP_RADIUS_M
        return cls(frame, lat0=lat0, threshold_m=threshold)

    def lookup(self, lat: float, lon: float) -> str:
        return str(self.lookup_many([lat], [lon])[0])

    def candidates(self, lat, lon):
        """(point, rank, distance_m, type_code) for every mapped road within the threshold."""
        xs, ys = _project(np.atleast_1d(lat), np.atleast_1d(lon), self.lat0)
        good = np.flatnonzero(np.isfinite(xs) & np.isfinite(ys))
        if self._tree is None or not len(good):
            return np.empty(0, np.int64), np.empty(0, np.int64), np.empty(0), np.empty(0, np.int8)
        pts = shapely.points(xs[good], ys[good])
        pi, gi = self._tree.query(pts, predicate="dwithin", distance=self.threshold_m)
        dist = shapely.distance(pts[pi], self._geoms[gi])
        keep = dist <= self.threshold_m + 1e-6
        code = self._code[gi[keep]]
        return good[pi[keep]], _RANKS[code], dist[keep], code

    def lookup_many(self, lat, lon) -> np.ndarray:
        n = len(np.atleast_1d(np.asarray(lat, dtype=float)))
        return best_class(n, *self.candidates(lat, lon))

    def snap_many(self, lat, lon, max_distance_m: float):
        """Project points onto their nearest mapped segment within max_distance_m.

        Returns snapped lat, lon, snap distance (m), and a found mask; points with
        no road in range stay NaN.
        """
        lat_a = np.atleast_1d(np.asarray(lat, dtype=float))
        lon_a = np.atleast_1d(np.asarray(lon, dtype=float))
        out_lat, out_lon, out_d = (np.full(len(lat_a), np.nan) for _ in range(3))
        xs, ys = _project(lat_a, lon_a, self.lat0)
        good = np.flatnonzero(np.isfinite(xs) & np.isfinite(ys))
        if self._tree is None or not len(good):
            return out_lat, out_lon, out_d, np.zeros(len(lat_a), bool)
        pts = shapely.points(xs[good], ys[good])
        (pi, gi), dist = self._tree.query_nearest(pts, max_distance=max_distance_m, return_distance=True, all_matches=False)
        geoms = self._geoms[gi]
        on = shapely.line_interpolate_point(geoms, shapely.line_locate_point(geoms, pts[pi]))
        sl, so = _unproject(shapely.get_x(on), shapely.get_y(on), self.lat0)
        idx = good[pi]
        out_lat[idx], out_lon[idx], out_d[idx] = sl, so, dist
        return out_lat, out_lon, out_d, np.isfinite(out_d)


def best_class(n: int, point, rank, dist, code) -> np.ndarray:
    """Higher class wins; equal class keeps the nearer segment."""
    out = np.full(n, ROAD_UNKNOWN, dtype=object)
    if not len(point):
        return out
    order = np.lexsort((dist, -rank, point))
    first = np.r_[True, point[order][1:] != point[order][:-1]]
    pick = order[first]
    out[point[pick]] = _TYPES[code[pick]]
    for t in set(out[point[pick]]):
        assert_known_class(t)
    return out


class ShardedRoadIndex:
    """Per-state shards in one directory; only one shard is in memory at a time."""

    PAD_DEG = 0.01

    def __init__(self, directory: str | Path, keep_loaded: bool = False):
        self.directory = Path(directory)
        self.keep_loaded = keep_loaded
        self.shards = {}
        for meta_path in sorted(self.directory.glob("*.meta.json")):
            self.shards[meta_path.name[: -len(".meta.json")]] = json.loads(meta_path.read_text())
        if not self.shards:
            raise FileNotFoundError(f"no road shards in {self.directory}")
        self.threshold_m = float(next(iter(self.shards.values())).get("threshold_m", LOOKUP_RADIUS_M))
        self._cache: dict[str, RoadClassIndex] = {}

    @property
    def segments_total(self) -> int:
        return int(sum(m["rows"] for m in self.shards.values()))

    def _each(self, lat, lon, pad_deg: float):
        lat_a = np.atleast_1d(np.asarray(lat, dtype=float))
        lon_a = np.atleast_1d(np.asarray(lon, dtype=float))
        for name, meta in self.shards.items():
            la0, lo0, la1, lo1 = meta["bbox"]
            inside = np.flatnonzero(
                (lat_a >= la0 - pad_deg) & (lat_a <= la1 + pad_deg) & (lon_a >= lo0 - pad_deg) & (lon_a <= lo1 + pad_deg)
            )
            if not len(inside):
                continue
            shard = self._cache.get(name) or RoadClassIndex.load(self.directory / f"{name}.parquet")
            if self.keep_loaded:
                self._cache[name] = shard
            yield shard, inside, lat_a[inside], lon_a[inside]
            del shard
            gc.collect()

    def lookup(self, lat: float, lon: float) -> str:
        return str(self.lookup_many([lat], [lon])[0])

    def lookup_many(self, lat, lon) -> np.ndarray:
        n = len(np.atleast_1d(np.asarray(lat, dtype=float)))
        parts = [(inside[p], r, d, c) for shard, inside, la, lo in self._each(lat, lon, self.PAD_DEG) for p, r, d, c in [shard.candidates(la, lo)]]
        if not parts:
            return np.full(n, ROAD_UNKNOWN, dtype=object)
        return best_class(n, *(np.concatenate(x) for x in zip(*parts)))

    def snap_many(self, lat, lon, max_distance_m: float):
        n = len(np.atleast_1d(np.asarray(lat, dtype=float)))
        out_lat, out_lon, out_d = np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.inf)
        for shard, inside, la, lo in self._each(lat, lon, max(self.PAD_DEG, max_distance_m / 70_000.0)):
            sl, so, sd, found = shard.snap_many(la, lo, max_distance_m)
            better = found & (sd < out_d[inside])
            tgt = inside[better]
            out_lat[tgt], out_lon[tgt], out_d[tgt] = sl[better], so[better], sd[better]
        found = np.isfinite(out_d)
        out_d[~found] = np.nan
        return out_lat, out_lon, out_d, found
