"""Validate downloaded New England crash Parquets against live service counts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd
import requests

from new_england_sources import SOURCES, STATE_BBOX

DATA_DIR = Path(__file__).resolve().parent / "data" / "new_england"
RAW_DIR = DATA_DIR / "raw"
NORM_DIR = DATA_DIR / "normalized"
META_DIR = DATA_DIR / "meta"


def service_count(url: str) -> int:
    r = requests.get(
        f"{url}/query",
        params={"where": "1=1", "returnCountOnly": "true", "f": "json"},
        timeout=120,
    )
    r.raise_for_status()
    return int(r.json()["count"])


def validate_state(state_key: str) -> dict:
    cfg = SOURCES[state_key]
    raw_path = RAW_DIR / f"{state_key.lower()}_crashes.parquet"
    norm_path = NORM_DIR / f"{state_key.lower()}_crashes.parquet"
    raw = pd.read_parquet(raw_path)
    norm = pd.read_parquet(norm_path)

    layer_counts = []
    expected = 0
    for url in cfg["urls"]:
        n = service_count(url)
        expected += n
        layer_counts.append({"url": url, "returnCountOnly": n})

    null_lat = int(norm["lat"].isna().sum())
    null_lon = int(norm["lon"].isna().sum())
    null_coords = int((norm["lat"].isna() | norm["lon"].isna()).sum())
    in_bbox = int((norm["in_state_bbox"] == True).sum())  # noqa: E712
    out_bbox = int((norm["in_state_bbox"] == False).sum())  # noqa: E712
    unknown_bbox = int(norm["in_state_bbox"].isna().sum())

    return {
        "state": state_key,
        "bbox": STATE_BBOX[state_key],
        "service_count_sum": expected,
        "raw_rows": len(raw),
        "normalized_rows": len(norm),
        "count_match": len(raw) == expected,
        "layers": layer_counts,
        "null_lat": null_lat,
        "null_lon": null_lon,
        "null_coords": null_coords,
        "in_state_bbox": in_bbox,
        "outside_state_bbox": out_bbox,
        "unknown_bbox": unknown_bbox,
        "severity_value_counts": {
            str(k): int(v) for k, v in norm["severity_kabco"].value_counts(dropna=False).items()
        },
        "mode_value_counts": {
            str(k): int(v) for k, v in norm["mode"].value_counts(dropna=False).items()
        },
        "wildlife_true": int(norm["wildlife"].fillna(False).sum()),
        "wildlife_null": int(norm["wildlife"].isna().sum()),
        "crash_ts_null": int(norm["crash_ts"].isna().sum()),
        "crash_ts_local_null": int(norm["crash_ts_local"].isna().sum())
        if "crash_ts_local" in norm.columns
        else None,
        "ts_min": str(norm["crash_ts"].min()) if norm["crash_ts"].notna().any() else None,
        "ts_max": str(norm["crash_ts"].max()) if norm["crash_ts"].notna().any() else None,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--states", default="ME,MA,CT,VT,RI")
    args = parser.parse_args()
    keys = [s.strip().upper() for s in args.states.split(",") if s.strip()]

    reports = {}
    for k in keys:
        print(f"[validate] {k}")
        reports[k] = validate_state(k)
        r = reports[k]
        status = "OK" if r["count_match"] else "MISMATCH"
        print(
            f"  {status} service={r['service_count_sum']:,} raw={r['raw_rows']:,} "
            f"null_coords={r['null_coords']:,} outside_bbox={r['outside_state_bbox']:,}"
        )

    META_DIR.mkdir(parents=True, exist_ok=True)
    out = META_DIR / "validation_report.json"
    out.write_text(json.dumps(reports, indent=2) + "\n")
    print(f"[done] {out}")


if __name__ == "__main__":
    main()
