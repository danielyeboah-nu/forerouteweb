"""crash_id uniqueness on the PR #1 snapshot (QA-1 / dataset card)."""
from collections import Counter

import pandas as pd

from . import loaders
from .config import STATES

COMPARE_COLS = ("lat", "lon", "crash_ts")
ATTR_COLS = ("severity_kabco", "mode", "wildlife")


def _same(a, b) -> bool:
    if pd.isna(a) and pd.isna(b):
        return True
    return a == b


def describe(state: str, norm: pd.DataFrame | None = None) -> dict:
    df = norm if norm is not None else loaders.load_normalized(state)
    n = len(df)
    unique = int(df["crash_id"].nunique())
    extra = n - unique
    vc = df["crash_id"].value_counts()
    repeated_ids = vc[vc > 1]
    exact_extra = int(df.duplicated(subset=["crash_id", *COMPARE_COLS], keep="first").sum())
    out = {
        "rows": n,
        "unique_crash_ids": unique,
        "repeated_ids": int(len(repeated_ids)),
        "extra_rows": int(extra),
        "repeat_count_distribution": {int(k): int(v) for k, v in repeated_ids.value_counts().sort_index().items()},
        "exact_duplicate_extra_rows": exact_extra,  # keep-first count on (id, ts, lat, lon)
    }
    if repeated_ids.empty:
        return out
    # Pairwise breakdown is defined for ids that appear exactly twice (VT).
    twice = repeated_ids[repeated_ids.eq(2)].index
    loc_only = ts_only = both = ident = ident_null = ident_attr = 0
    if len(twice):
        sub = df[df["crash_id"].isin(twice)]
        for _, g in sub.groupby("crash_id", sort=False):
            a, b = g.iloc[0], g.iloc[1]
            loc = _same(a["lat"], b["lat"]) and _same(a["lon"], b["lon"])
            ts = _same(a["crash_ts"], b["crash_ts"])
            if loc and ts:
                ident += 1
                if pd.isna(a["lat"]) or pd.isna(b["lat"]):
                    ident_null += 1
                if any(not _same(a[c], b[c]) for c in ATTR_COLS if c in g.columns):
                    ident_attr += 1
            elif (not loc) and (not ts):
                both += 1
            elif not loc:
                loc_only += 1
            else:
                ts_only += 1
        out["pairs_of_two"] = {
            "count": int(len(twice)),
            "identical_id_ts_lat_lon": ident,
            "identical_including_null_coords": ident_null,
            "identical_except_severity_mode_or_wildlife": ident_attr,
            "location_only_differs": loc_only,
            "time_only_differs": ts_only,
            "location_and_time_differ": both,
            "location_differs": loc_only + both,
            "time_differs": ts_only + both,
        }
    return out


def all_states() -> dict:
    return {s: describe(s) for s in STATES}
