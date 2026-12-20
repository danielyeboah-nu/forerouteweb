"""Build the shared New England road index.

    python -m foreroute_ml.roads --download ml/generated/osm/new-england-latest.osm.pbf --out ml/generated/roads/ne_roads.parquet
    python -m foreroute_ml.roads --pbf ml/generated/osm/new-england-latest.osm.pbf --out ml/generated/roads/ne_roads.parquet
    python -m foreroute_ml.roads --pbf-dir ml/generated/osm --out ml/generated/roads/ne   # per-state shards
"""
from __future__ import annotations

import argparse
from pathlib import Path

from .osm import COVERED_STATES, build_index_from_source, build_state_shards, download_geofabrik_ne


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Build the shared OSM New England road-class index")
    parser.add_argument("--pbf", type=Path, default=None, help="Local Geofabrik .osm.pbf")
    parser.add_argument("--osm-xml", type=Path, default=None, help="Local .osm XML extract")
    parser.add_argument("--download", type=Path, default=None, help="Download the Geofabrik NE PBF to this path")
    parser.add_argument("--pbf-dir", type=Path, default=None, help="Directory of Geofabrik <state>-latest.osm.pbf extracts")
    parser.add_argument("--states", default=",".join(COVERED_STATES))
    parser.add_argument("--out", type=Path, required=True, help="Parquet index path, or shard directory with --pbf-dir")
    args = parser.parse_args(argv)
    if args.pbf_dir is not None:
        built = build_state_shards(args.pbf_dir, args.out, [s.strip() for s in args.states.split(",") if s.strip()])
        print(f"[roads] wrote {len(built)} shards to {args.out} ({sum(built.values()):,} segments)", flush=True)
        return
    source = args.osm_xml
    if args.download is not None:
        print(f"[roads] downloading Geofabrik NE extract to {args.download}", flush=True)
        source = download_geofabrik_ne(args.download)
    elif args.pbf is not None:
        source = args.pbf
    if source is None:
        raise SystemExit("pass --pbf, --osm-xml, or --download")
    index = build_index_from_source(source)
    index.save(args.out)
    print(f"[roads] wrote {args.out} ({len(index.segments):,} segments)", flush=True)


if __name__ == "__main__":
    main()
