"""Data audit for Q7 (timezones), Q6 (label severity) and Q5 (animal crashes). Writes audit/audit_results.json."""
import json

import pandas as pd

from . import funnel, loaders, states
from .config import AUDIT_DIR, ROOT, STATES
from .timestamps import is_dst
from . import duplicates

ANIMAL = ["deer", "moose", "other_wild", "animal_other", "domestic"]


def _counts(s: pd.Series) -> dict:
    return {str(k): int(v) for k, v in s.value_counts(dropna=False).sort_index().items()}


def q7_offsets(state: str) -> dict:
    spec = states.SPECS[state]
    df = loaders.load_joined(state, spec.local_hour_cols)
    lh = spec.local_hour(df)
    ok = df["crash_ts"].notna() & lh.notna()
    ts, lh = df.loc[ok, "crash_ts"], lh[ok].astype(int)
    off = (ts.dt.hour - lh) % 24
    dst = is_dst(ts.dt.tz_convert("America/New_York"))  # DST judged on the true-UTC reading
    tab = pd.crosstab(off, dst)
    return {
        "compared_rows": int(ok.sum()),
        "local_field": spec.local_hour_cols[0],
        "offset_hours_by_dst": {f"{int(o)}h": {("dst" if c else "standard"): int(tab.loc[o, c]) for c in tab.columns} for o in tab.index},
    }


def q7_vt_daynight() -> dict:
    df = loaders.load_joined("VT", ["DayNight"])
    df = df[df["crash_ts"].notna()]
    out = {}
    for name, months in {"jun_jul": [6, 7], "dec_jan": [12, 1]}.items():
        d = df[df["crash_ts"].dt.month.isin(months)]
        tab = pd.crosstab(d["crash_ts"].dt.hour, d["DayNight"].fillna("null").replace("", "blank"))
        out[name] = {int(h): {k: int(v) for k, v in row.items() if v} for h, row in tab.iterrows()}
    return out


def hour_profiles(frames: dict) -> dict:
    out = {}
    for s, df in frames.items():
        d = df[df["crash_ts"].notna()]
        labelled = d["crash_ts"].dt.hour.value_counts().sort_index()
        local = d["local_ts"].dt.hour.value_counts().sort_index()
        lt = d["local_ts"].dt.tz_localize(None)
        out[s] = {
            "pr1_utc_label_hour_counts": {int(k): int(v) for k, v in labelled.items()},
            "corrected_local_hour_counts": {int(k): int(v) for k, v in local.items()},
            "corrected_local_peak_hour": int(local.idxmax()),
            "corrected_local_min_hour": int(local.idxmin()),
            "exact_local_midnight_rows": int(((lt.dt.hour == 0) & (lt.dt.minute == 0) & (lt.dt.second == 0)).sum()),
        }
    return out


def boston_training_hours() -> dict:
    p = ROOT / "repo" / "ml" / "data" / "boston_crash_dataset.csv"
    df = pd.read_csv(p, usecols=["ts", "hour_of_day", "label"])
    pos = df[df["label"] == 1]
    h = pos["hour_of_day"].value_counts().sort_index()
    return {"file": "ml/data/boston_crash_dataset.csv", "positives": int(len(pos)),
            "hour_of_day_counts_positives": {int(k): int(v) for k, v in h.items()},
            "peak_hour": int(h.idxmax()), "min_hour": int(h.idxmin())}


def q17_boston_overlap() -> dict:
    ma = loaders.load_joined("MA", ["CITY_TOWN_NAME"], ["crash_ts", "lat", "lon"])
    yr = ma["crash_ts"].dt.year
    bbox = ma["lat"].between(42.20, 42.45) & ma["lon"].between(-71.20, -70.95)  # Boston model bbox
    city = ma["CITY_TOWN_NAME"].str.upper().eq("BOSTON")
    b = pd.read_csv(ROOT / "repo" / "ml" / "data" / "boston_crash_dataset.csv", usecols=["ts", "label"])
    bpos = pd.to_datetime(b.loc[b["label"] == 1, "ts"], utc=True, format="mixed")
    return {
        "massdot_rows_in_boston_model_bbox_by_year": _counts(yr[bbox].astype("Int64")),
        "massdot_rows_city_boston_by_year": _counts(yr[city].astype("Int64")),
        "boston_vz_training_positives_by_year": _counts(bpos.dt.year),
        "raw_boston_file": "ml/data/boston_crashes.csv is a symlink to a local Mac path; not in the repo",
    }


def q6_severity(windowed: dict) -> dict:
    out = {}
    for s, df in windowed.items():
        sev = df["severity"]
        out[s] = {
            "rows": int(len(df)),
            "severity_counts": _counts(sev),
            "label_all_crashes": int(len(df)),
            "label_injury_plus_KABC": int(sev.isin(["K", "A", "B", "C", "I"]).sum()),
            "label_KAB": int(sev.isin(["K", "A", "B"]).sum()) if s != "VT" else None,
            "unknown_severity": int((sev == "U").sum()),
            "by_year": {int(y): _counts(g["severity"]) for y, g in df.groupby(df["local_ts"].dt.year)},
        }
    return out


def q5_animal(windowed: dict) -> dict:
    out = {}
    for s, df in windowed.items():
        a = df["animal_class"]
        primary = a.isin(ANIMAL)
        rec = {
            "rows": int(len(df)),
            "source_fields": list(states.SPECS[s].animal_cols) or None,
            "animal_class_counts": _counts(a),
            "animal_primary_rows": int(primary.sum()),
            "animal_primary_share": round(float(primary.mean()), 4),
            "animal_primary_by_severity": _counts(df.loc[primary, "severity"]),
        }
        if "wildlife" in df.columns:
            rec["pr1_wildlife_flag_rows"] = int(df["wildlife"].sum())
            rec["flag_not_primary"] = int((df["wildlife"] & ~primary).sum())
            rec["primary_not_flag"] = int((~df["wildlife"] & primary).sum())
        out[s] = rec
    return out


def main():
    frames = {s: funnel.load_state_frame(s) for s in STATES}
    windowed, funnels = {}, {}
    for s, df in frames.items():
        w, steps = funnel.run(s, df)
        windowed[s] = w
        funnels[s] = steps
    results = {
        "q7": {
            "basis": {
                s: {
                    "detected": frames[s].attrs.get("ts_basis"),
                    "e841c8c_documented": states.SPECS[s].ts_basis,
                    "crash_ts_local_present": "crash_ts_local" in frames[s].columns,
                    "evidence": states.SPECS[s].ts_evidence,
                }
                for s in STATES
            },
            "offsets": {s: q7_offsets(s) for s in ("ME", "MA", "CT", "RI")},
            "vt_daynight_by_labelled_hour": q7_vt_daynight(),
            "hour_profiles": hour_profiles(frames),
            "boston_training_set": boston_training_hours(),
        },
        "q17": q17_boston_overlap(),
        "funnel": {s: [{"step": n, "rows": r} for n, r in steps] for s, steps in funnels.items()},
        "q6": q6_severity(windowed),
        "q5": q5_animal(windowed),
        "duplicates": duplicates.all_states(),
    }
    AUDIT_DIR.mkdir(exist_ok=True)
    (AUDIT_DIR / "audit_results.json").write_text(json.dumps(results, indent=2))
    print(f"wrote {AUDIT_DIR / 'audit_results.json'}")


if __name__ == "__main__":
    main()
