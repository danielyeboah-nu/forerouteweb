"""Build the shared index from OSM XML or a Geofabrik PBF extract."""
from __future__ import annotations

import xml.etree.ElementTree as ET
import gc
from pathlib import Path

import pandas as pd
import requests

from ..schema import ROAD_INDEX_STATES
from .index import RoadClassIndex
from .taxonomy import classify_tags

# Geofabrik New England extract: CT, MA, ME, NH, RI, VT.
GEOFABRIK_NE_URL = "https://download.geofabrik.de/north-america/us/new-england-latest.osm.pbf"
GEOFABRIK_STATE_URL = "https://download.geofabrik.de/north-america/us/{slug}-latest.osm.pbf"
STATE_SLUGS = {
    "ME": "maine",
    "MA": "massachusetts",
    "CT": "connecticut",
    "VT": "vermont",
    "RI": "rhode-island",
    "NH": "new-hampshire",
}
NE_LAT = (40.95, 47.50)
NE_LON = (-73.80, -66.90)
COVERED_STATES = ROAD_INDEX_STATES


def _in_ne(lat: float, lon: float) -> bool:
    return NE_LAT[0] <= lat <= NE_LAT[1] and NE_LON[0] <= lon <= NE_LON[1]


def _rows_to_frame(rows: list[tuple]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=["lat1", "lon1", "lat2", "lon2", "road_type", "highway", "bridge", "tunnel"])


def segments_from_osm_xml(source: str | Path) -> pd.DataFrame:
    text = source
    if isinstance(source, Path) or (isinstance(source, str) and not str(source).lstrip().startswith("<")):
        root = ET.parse(str(source)).getroot()
    else:
        root = ET.fromstring(str(text))
    nodes: dict[str, tuple[float, float]] = {}
    for node in root.findall("node"):
        nodes[node.get("id")] = (float(node.get("lat")), float(node.get("lon")))
    rows = []
    for way in root.findall("way"):
        tags = {tag.get("k"): tag.get("v") for tag in way.findall("tag")}
        road_type = classify_tags(tags.get("highway"), tags.get("bridge"), tags.get("tunnel"))
        if road_type is None:
            continue
        coords = [nodes[ref] for ref in (nd.get("ref") for nd in way.findall("nd")) if ref in nodes]
        for (lat1, lon1), (lat2, lon2) in zip(coords, coords[1:]):
            mid_lat = (lat1 + lat2) / 2.0
            mid_lon = (lon1 + lon2) / 2.0
            if not _in_ne(mid_lat, mid_lon):
                continue
            rows.append(
                (
                    lat1,
                    lon1,
                    lat2,
                    lon2,
                    road_type,
                    tags.get("highway"),
                    tags.get("bridge"),
                    tags.get("tunnel"),
                )
            )
    return _rows_to_frame(rows)


def segments_from_pbf(path: str | Path) -> pd.DataFrame:
    """Read a Geofabrik PBF. Requires the ``osmium`` package (import name)."""
    try:
        import osmium
    except ImportError as exc:
        raise ImportError(
            "Reading OSM PBF requires the osmium package (pip install osmium). "
            "OSM XML is supported without it."
        ) from exc

    rows: list[tuple] = []

    class _Handler(osmium.SimpleHandler):
        def way(self, w):  # noqa: N802 - osmium callback name
            highway = w.tags.get("highway")
            bridge = w.tags.get("bridge")
            tunnel = w.tags.get("tunnel")
            road_type = classify_tags(highway, bridge, tunnel)
            if road_type is None:
                return
            try:
                coords = [(n.lat, n.lon) for n in w.nodes]
            except osmium.InvalidLocationError:
                return
            for (lat1, lon1), (lat2, lon2) in zip(coords, coords[1:]):
                if not _in_ne((lat1 + lat2) / 2.0, (lon1 + lon2) / 2.0):
                    continue
                if lat1 == lat2 and lon1 == lon2:
                    continue
                rows.append((lat1, lon1, lat2, lon2, road_type, highway, bridge, tunnel))

    _Handler().apply_file(str(path), locations=True)
    return _rows_to_frame(rows)


def download_geofabrik_ne(dest: str | Path, session: requests.Session | None = None, force: bool = False) -> Path:
    """Stream the New England PBF into ``dest``. Callers keep it out of git."""
    dest = Path(dest)
    if dest.exists() and dest.stat().st_size > 0 and not force:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    sess = session or requests.Session()
    with sess.get(GEOFABRIK_NE_URL, stream=True, timeout=120) as response:
        response.raise_for_status()
        tmp = dest.with_suffix(dest.suffix + ".partial")
        with tmp.open("wb") as handle:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    handle.write(chunk)
        tmp.replace(dest)
    return dest


def build_index_from_source(source: str | Path) -> RoadClassIndex:
    path = Path(source)
    if path.suffix.lower() == ".pbf":
        segments = segments_from_pbf(path)
    else:
        segments = segments_from_osm_xml(path)
    return RoadClassIndex.from_segments(segments)


def build_state_shards(pbf_dir: str | Path, out_dir: str | Path, states=COVERED_STATES, log=print) -> dict:
    """One Geofabrik state extract at a time into per-state shards, so peak memory is one state."""
    pbf_dir, out_dir = Path(pbf_dir), Path(out_dir)
    built = {}
    for state in states:
        pbf = pbf_dir / f"{STATE_SLUGS[state]}-latest.osm.pbf"
        if not pbf.exists():
            log(f"[roads] {state}: missing {pbf}, skipped")
            continue
        segments = segments_from_pbf(pbf)
        index = RoadClassIndex.from_segments(segments)
        index.save(out_dir / f"{state}.parquet", state=state, source=pbf.name)
        built[state] = int(len(index.segments))
        log(f"[roads] {state}: {built[state]:,} segments")
        del segments, index
        gc.collect()
    return built
