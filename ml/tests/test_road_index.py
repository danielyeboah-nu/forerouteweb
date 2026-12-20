"""OSM road-class index: five classes, 25 m cutoff, never a silent arterial."""
import numpy as np
import pandas as pd
import pytest

from foreroute_ml.enrichment.road_class import OsmRoadClassEnricher, get_road_enricher
from foreroute_ml.roads import RoadClassIndex, classify_tags
from foreroute_ml.roads.index import M_PER_DEG_LAT
from foreroute_ml.roads.osm import segments_from_osm_xml, segments_from_pbf
from foreroute_ml.schema import ROAD_UNKNOWN

LAT0 = 42.0


def _east(lon, meters):
    return lon + meters / (M_PER_DEG_LAT * np.cos(np.deg2rad(LAT0)))


def _north(lat, meters):
    return lat + meters / M_PER_DEG_LAT


def _segment(lat, lon, road_type, highway):
    return {
        "lat1": lat,
        "lon1": lon,
        "lat2": lat,
        "lon2": _east(lon, 200),
        "road_type": road_type,
        "highway": highway,
        "bridge": "yes" if road_type == "bridge" else None,
        "tunnel": "yes" if road_type == "tunnel" else None,
    }


def _index():
    rows = [
        _segment(42.00, -71.0, "highway", "motorway"),
        _segment(42.01, -71.0, "arterial", "primary"),
        _segment(42.02, -71.0, "residential", "residential"),
        _segment(42.03, -71.0, "bridge", "primary"),
        _segment(42.04, -71.0, "tunnel", "motorway"),
        _segment(42.05, -71.0, "residential", "residential"),
        _segment(_north(42.05, 28), -71.0, "bridge", "primary"),
    ]
    return RoadClassIndex.from_segments(pd.DataFrame(rows))


def _mid(lat):
    return lat, _east(-71.0, 100)


def test_five_classes_and_unknown_beyond_25m():
    index = _index()
    expected = {
        42.00: "highway",
        42.01: "arterial",
        42.02: "residential",
        42.03: "bridge",
        42.04: "tunnel",
    }
    for lat, road in expected.items():
        point_lat = _north(lat, 10)
        point_lon = _mid(lat)[1]
        assert index.lookup(point_lat, point_lon) == road
    far_lat = _north(42.02, 40)
    assert index.lookup(far_lat, _mid(42.02)[1]) == ROAD_UNKNOWN
    assert index.lookup(far_lat, _mid(42.02)[1]) != "arterial"


def test_highest_class_within_25m_not_nearest():
    index = _index()
    # 10 m north of the residential way, 18 m south of the parallel bridge.
    lat = _north(42.05, 10)
    lon = _mid(42.05)[1]
    assert index.lookup(lat, lon) == "bridge"


def test_roundtrip_and_enricher_share_the_index(tmp_path):
    index = _index()
    path = tmp_path / "roads.parquet"
    index.save(path)
    loaded = RoadClassIndex.load(path)
    lat, lon = _north(42.00, 10), _mid(42.00)[1]
    assert loaded.lookup(lat, lon) == index.lookup(lat, lon)
    enricher = OsmRoadClassEnricher(index=loaded)
    frame = pd.DataFrame({"lat": [lat, _north(42.02, 40)], "lon": [lon, _mid(42.02)[1]]})
    out = enricher.attach(frame)
    assert out["road_type"].tolist() == ["highway", "unknown"]
    assert "arterial" not in set(out["road_type"])
    with pytest.raises(FileNotFoundError):
        OsmRoadClassEnricher()
    stub = get_road_enricher("stub").attach(frame)
    assert set(stub["road_type"]) == {"unknown"}


def test_osm_xml_tags_and_footway_dropped():
    xml = """
    <osm>
      <node id="1" lat="42.0" lon="-71.0"/>
      <node id="2" lat="42.0" lon="-70.999"/>
      <node id="3" lat="42.001" lon="-71.0"/>
      <node id="4" lat="42.001" lon="-70.999"/>
      <node id="5" lat="42.002" lon="-71.0"/>
      <node id="6" lat="42.002" lon="-70.999"/>
      <way id="10"><nd ref="1"/><nd ref="2"/>
        <tag k="highway" v="motorway"/></way>
      <way id="11"><nd ref="3"/><nd ref="4"/>
        <tag k="highway" v="primary"/><tag k="bridge" v="yes"/></way>
      <way id="12"><nd ref="5"/><nd ref="6"/>
        <tag k="highway" v="footway"/></way>
    </osm>
    """
    segments = segments_from_osm_xml(xml)
    assert set(segments["road_type"]) == {"highway", "bridge"}
    assert classify_tags("footway") is None
    assert classify_tags("primary", bridge="yes") == "bridge"
    assert classify_tags("motorway", tunnel="yes") == "tunnel"
    assert classify_tags("secondary") == "arterial"
    assert classify_tags("residential") == "residential"
    assert classify_tags(None) is None
    index = RoadClassIndex.from_segments(segments)
    # Footway corridor has no mapped segment, so the lookup stays unknown.
    assert index.lookup(42.002, -70.9995) == "unknown"


def test_pbf_roundtrip(tmp_path):
    osmium = pytest.importorskip("osmium")
    path = tmp_path / "tiny.osm.pbf"
    writer = osmium.SimpleWriter(str(path))
    writer.add_node(osmium.osm.mutable.Node(id=1, location=(-71.0, 42.0)))
    writer.add_node(osmium.osm.mutable.Node(id=2, location=(-70.999, 42.0)))
    writer.add_way(
        osmium.osm.mutable.Way(id=10, nodes=[1, 2], tags={"highway": "trunk", "bridge": "yes"})
    )
    writer.close()
    segments = segments_from_pbf(path)
    assert segments["road_type"].tolist() == ["bridge"]


def test_sharded_index_matches_single_index_across_border(tmp_path):
    from foreroute_ml.roads.index import ShardedRoadIndex

    a = pd.DataFrame({"lat1": [42.0], "lon1": [-71.5], "lat2": [42.0], "lon2": [-71.0], "road_type": ["residential"]})
    b = pd.DataFrame({"lat1": [42.0001], "lon1": [-71.2], "lat2": [42.0001], "lon2": [-70.5], "road_type": ["highway"]})
    RoadClassIndex.from_segments(a).save(tmp_path / "AA.parquet")
    RoadClassIndex.from_segments(b).save(tmp_path / "BB.parquet")
    sharded = RoadClassIndex.load(tmp_path)
    assert isinstance(sharded, ShardedRoadIndex)
    single = RoadClassIndex.from_segments(pd.concat([a, b], ignore_index=True))
    lat, lon = [42.0, 42.0, 42.0, 42.01], [-71.4, -71.1, -70.6, -71.1]
    assert sharded.lookup_many(lat, lon).tolist() == single.lookup_many(lat, lon).tolist() == ["residential", "highway", "highway", "unknown"]
    slat, slon, dist, found = sharded.snap_many([42.0009], [-71.4], 150.0)
    assert found.all() and abs(slat[0] - 42.0) < 1e-6 and dist[0] < 150
