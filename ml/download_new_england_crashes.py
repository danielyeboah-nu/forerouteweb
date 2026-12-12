"""Download New England statewide crash FeatureServers into compressed Parquet.

Shared ArcGIS REST paginator (maxRecordCount 2000, outSR=4326) with per-state
config in new_england_sources.py. Writes raw (all fields) and normalized files
under ml/data/new_england/. Does not retrain or touch the Boston model.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import requests
from tqdm import tqdm

from new_england_sources import NH_NOTE, SOURCES

DATA_DIR = Path(__file__).resolve().parent / "data" / "new_england"
RAW_DIR = DATA_DIR / "raw"
NORM_DIR = DATA_DIR / "normalized"
META_DIR = DATA_DIR / "meta"

SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "ForeRoute-crash-ingest/1.0"})


def query_count(url: str) -> int:
    r = SESSION.get(
        f"{url}/query",
        params={"where": "1=1", "returnCountOnly": "true", "f": "json"},
        timeout=120,
    )
    r.raise_for_status()
    data = r.json()
    if "error" in data:
        raise RuntimeError(f"count failed for {url}: {data['error']}")
    return int(data["count"])


def layer_meta(url: str) -> dict[str, Any]:
    r = SESSION.get(url, params={"f": "json"}, timeout=60)
    r.raise_for_status()
    return r.json()


def object_id_field(url: str) -> str:
    return str(layer_meta(url).get("objectIdField") or "OBJECTID")


def layer_page_size(url: str, requested: int) -> int:
    # MassDOT OPEN layers advertise maxRecordCount=1000; requesting 2000 silently truncates.
    mrc = int(layer_meta(url).get("maxRecordCount") or requested)
    return max(1, min(requested, mrc))


def _features_to_rows(feats: list[dict]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for feat in feats:
        attrs = dict(feat.get("attributes") or {})
        geom = feat.get("geometry") or {}
        attrs["_geom_x"] = geom.get("x")
        attrs["_geom_y"] = geom.get("y")
        rows.append(attrs)
    return rows


def _request_json(
    url: str, params: dict, *, method: str = "GET", max_attempts: int = 6
) -> dict:
    last_err: str | None = None
    for attempt in range(max_attempts):
        try:
            if method.upper() == "POST":
                r = SESSION.post(f"{url}/query", data=params, timeout=180)
            else:
                r = SESSION.get(f"{url}/query", params=params, timeout=180)
            r.raise_for_status()
            data = r.json()
            if "error" in data:
                last_err = str(data["error"])
            else:
                return data
        except Exception as e:
            last_err = repr(e)
        time.sleep(min(2**attempt, 30) + 0.25 * attempt)
    raise RuntimeError(f"query failed for {url}: {last_err}")


def _get_json(url: str, params: dict, max_attempts: int = 6) -> dict:
    return _request_json(url, params, method="GET", max_attempts=max_attempts)


def fetch_page(
    url: str,
    offset: int,
    page_size: int,
    oid_field: str,
    out_fields: str = "*",
) -> list[dict[str, Any]]:
    # orderByFields is required for stable resultOffset on several MassDOT layers
    data = _get_json(
        url,
        {
            "where": "1=1",
            "outFields": out_fields,
            "returnGeometry": "true",
            "outSR": 4326,
            "orderByFields": oid_field,
            "resultOffset": offset,
            "resultRecordCount": page_size,
            "f": "json",
        },
    )
    return _features_to_rows(data.get("features") or [])


def fetch_by_oids(
    url: str, oids: list[int], oid_field: str, out_fields: str = "*"
) -> list[dict[str, Any]]:
    if not oids:
        return []
    # POST — GET query strings truncate when packing ~2000 OBJECTIDs
    where = f"{oid_field} IN ({','.join(str(x) for x in oids)})"
    data = _request_json(
        url,
        {
            "where": where,
            "outFields": out_fields,
            "returnGeometry": "true",
            "outSR": 4326,
            "f": "json",
        },
        method="POST",
    )
    return _features_to_rows(data.get("features") or [])


def download_layer_by_oids(
    url: str, page_size: int = 2000, workers: int = 4
) -> pd.DataFrame:
    total = query_count(url)
    oid = object_id_field(url)
    page_size = layer_page_size(url, page_size)
    data = _get_json(url, {"where": "1=1", "returnIdsOnly": "true", "f": "json"}, max_attempts=8)
    uniq_ids = [int(x) for x in (data.get("objectIds") or [])]
    print(
        f"  [oids] {url}\n         count={total:,} ids={len(uniq_ids):,} "
        f"page={page_size} workers={workers}"
    )
    if len(uniq_ids) != total:
        print(f"  [warn] id list {len(uniq_ids):,} != service count {total:,}")
    batches = [uniq_ids[i : i + page_size] for i in range(0, len(uniq_ids), page_size)]
    batch_rows: dict[int, list[dict]] = {}
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {
            ex.submit(fetch_by_oids, url, batch, oid): idx
            for idx, batch in enumerate(batches)
        }
        for fut in tqdm(as_completed(futs), total=len(futs), desc="  oid", leave=False):
            batch_rows[futs[fut]] = fut.result()
    rows: list[dict] = []
    for idx in range(len(batches)):
        rows.extend(batch_rows[idx])
    if len(rows) != total:
        print(f"  [warn] downloaded {len(rows):,} != service count {total:,}")
    return pd.DataFrame(rows)


def download_layer(url: str, page_size: int = 2000, workers: int = 4) -> pd.DataFrame:
    total = query_count(url)
    oid = object_id_field(url)
    page_size = layer_page_size(url, page_size)
    offsets = list(range(0, total, page_size))
    print(
        f"  [layer] {url}\n          count={total:,} pages={len(offsets)} "
        f"page={page_size} workers={workers} oid={oid}"
    )

    pages: dict[int, list[dict]] = {}
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {
            ex.submit(fetch_page, url, off, page_size, oid): off for off in offsets
        }
        for fut in tqdm(as_completed(futs), total=len(futs), desc="  pages", leave=False):
            pages[futs[fut]] = fut.result()
    rows: list[dict] = []
    for off in offsets:
        rows.extend(pages[off])

    if len(rows) != total:
        print(
            f"  [warn] offset download {len(rows):,} != {total:,}; "
            "falling back to objectId POST batches"
        )
        return download_layer_by_oids(url, page_size=page_size, workers=workers)

    return pd.DataFrame(rows)


def write_parquet(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # Stringify nested / odd types so pyarrow stays happy across heterogeneous pages
    for col in df.columns:
        if df[col].dtype == object:
            sample = df[col].dropna().head(20)
            if any(isinstance(v, (dict, list)) for v in sample):
                df[col] = df[col].map(
                    lambda v: json.dumps(v) if isinstance(v, (dict, list)) else v
                )
    table = pa.Table.from_pandas(df, preserve_index=False)
    pq.write_table(table, path, compression="zstd")
    print(f"  [write] {path} · {len(df):,} rows · {path.stat().st_size / 1e6:.1f} MB")


def download_state(state_key: str, workers: int = 4, skip_existing: bool = False) -> dict[str, Any]:
    cfg = SOURCES[state_key]
    raw_path = RAW_DIR / f"{state_key.lower()}_crashes.parquet"
    norm_path = NORM_DIR / f"{state_key.lower()}_crashes.parquet"
    meta_path = META_DIR / f"{state_key.lower()}_download.json"

    if skip_existing and raw_path.exists() and norm_path.exists():
        print(f"[{state_key}] skip existing {raw_path.name}")
        return json.loads(meta_path.read_text()) if meta_path.exists() else {}

    print(f"[{state_key}] {cfg['name']}")
    layer_meta = []
    frames = []
    expected = 0
    for url in cfg["urls"]:
        n = query_count(url)
        expected += n
        df = download_layer(url, page_size=int(cfg["page_size"]), workers=workers)
        df["_source_url"] = url
        frames.append(df)
        layer_meta.append({"url": url, "service_count": n, "downloaded": len(df)})

    raw = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    write_parquet(raw, raw_path)

    normalize = cfg["normalize"]
    norm = normalize(raw)
    write_parquet(norm, norm_path)

    meta = {
        "state": state_key,
        "name": cfg["name"],
        "downloaded_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "service_count_sum": expected,
        "raw_rows": len(raw),
        "normalized_rows": len(norm),
        "layers": layer_meta,
        "raw_path": str(raw_path.relative_to(DATA_DIR.parent.parent)),
        "normalized_path": str(norm_path.relative_to(DATA_DIR.parent.parent)),
        "null_coords": int(norm["lat"].isna().sum() + (norm["lat"].notna() & norm["lon"].isna()).sum()),
        "outside_bbox": int((norm["in_state_bbox"] == False).sum()),  # noqa: E712
        "wildlife_true": int(norm["wildlife"].fillna(False).sum()),
        "wildlife_null": int(norm["wildlife"].isna().sum()),
    }
    META_DIR.mkdir(parents=True, exist_ok=True)
    meta_path.write_text(json.dumps(meta, indent=2) + "\n")
    print(
        f"[{state_key}] done raw={meta['raw_rows']:,} "
        f"null_coords={meta['null_coords']:,} outside_bbox={meta['outside_bbox']:,}"
    )
    return meta


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--states",
        default="ME,MA,CT,VT,RI",
        help="Comma-separated state keys (default: ME,MA,CT,VT,RI). NH is documented only.",
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--skip-existing", action="store_true")
    args = parser.parse_args()

    keys = [s.strip().upper() for s in args.states.split(",") if s.strip()]
    for k in keys:
        if k == "NH":
            print(f"[NH] {NH_NOTE}")
            continue
        if k not in SOURCES:
            sys.exit(f"unknown state {k}; choose from {list(SOURCES)} or NH")

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    summary = {"states": {}, "nh_note": NH_NOTE}
    for k in keys:
        if k == "NH":
            continue
        summary["states"][k] = download_state(k, workers=args.workers, skip_existing=args.skip_existing)

    out = META_DIR / "download_summary.json"
    META_DIR.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=2) + "\n")
    print(f"[done] summary → {out}")


if __name__ == "__main__":
    main()
