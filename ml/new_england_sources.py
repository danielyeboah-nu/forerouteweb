"""Per-state ArcGIS FeatureServer configs and normalized-schema mappers."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

# Rough administrative envelopes for in-bbox validation (WGS84).
STATE_BBOX: dict[str, tuple[float, float, float, float]] = {
    # (min_lon, min_lat, max_lon, max_lat)
    "ME": (-71.20, 42.95, -66.85, 47.50),
    "MA": (-73.55, 41.20, -69.85, 42.95),
    "CT": (-73.75, 40.95, -71.75, 42.10),
    "VT": (-73.45, 42.70, -71.45, 45.05),
    "RI": (-71.95, 41.10, -71.05, 42.05),
}

MODE_PED = "pedestrian"
MODE_BIKE = "cyclist"
MODE_MV = "vehicle"

LOCAL_TZ = "America/New_York"

NORMALIZED_COLS = [
    "source",
    "state",
    "crash_id",
    "lat",
    "lon",
    "crash_ts",
    "crash_ts_local",
    "severity_kabco",
    "mode",
    "wildlife",
    "in_state_bbox",
]


def _series_or_empty(df: pd.DataFrame, col: str) -> pd.Series:
    if col in df.columns:
        return df[col]
    return pd.Series([None] * len(df), index=df.index)


def _to_ts(series: pd.Series) -> pd.Series:
    """ArcGIS dates are usually epoch ms; fall back to pandas parsing."""
    if series.empty:
        return pd.Series(dtype="datetime64[ns, UTC]")
    num = pd.to_numeric(series, errors="coerce")
    # Prefer ms when values look like epoch milliseconds
    if num.notna().any() and num.dropna().median() > 1e12:
        return pd.to_datetime(num, unit="ms", utc=True, errors="coerce")
    if num.notna().any() and num.dropna().median() > 1e9:
        return pd.to_datetime(num, unit="s", utc=True, errors="coerce")
    return pd.to_datetime(series, utc=True, errors="coerce")


def _ensure_utc(series: pd.Series) -> pd.Series:
    if series.empty:
        return pd.Series(dtype="datetime64[ns, UTC]")
    if getattr(series.dtype, "tz", None) is not None:
        return series.dt.tz_convert("UTC")
    return pd.to_datetime(series, utc=True, errors="coerce")


def _local_wall_as_utc_to_true_utc(series: pd.Series) -> pd.Series:
    """Convert America/New_York wall times that were incorrectly labeled UTC.

    Ambiguous DST times use the earlier (DST) occurrence; nonexistent spring-
    forward times shift forward by one hour.
    """
    labeled_utc = _ensure_utc(series)
    wall = labeled_utc.dt.tz_localize(None)
    local = wall.dt.tz_localize(
        LOCAL_TZ,
        ambiguous=True,
        nonexistent="shift_forward",
    )
    return local.dt.tz_convert("UTC")


def _to_local(utc_ts: pd.Series) -> pd.Series:
    return _ensure_utc(utc_ts).dt.tz_convert(LOCAL_TZ)


def _wildlife_bool(mask: pd.Series) -> pd.Series:
    return mask.fillna(False).astype("boolean")


def _yn_mask(series: pd.Series) -> pd.Series:
    s = series.astype(str).str.strip().str.upper()
    return s.isin({"Y", "YES", "TRUE", "1", "T"})


def _most_vulnerable(ped: pd.Series, bike: pd.Series) -> pd.Series:
    out = pd.Series(MODE_MV, index=ped.index, dtype=object)
    out = out.mask(bike.fillna(False), MODE_BIKE)
    out = out.mask(ped.fillna(False), MODE_PED)
    return out


def _contains(series: pd.Series, needles: tuple[str, ...]) -> pd.Series:
    s = series.fillna("").astype(str).str.casefold()
    mask = pd.Series(False, index=series.index)
    for n in needles:
        mask = mask | s.str.contains(n.casefold(), regex=False)
    return mask


def _kabco_from_series(series: pd.Series) -> pd.Series:
    s = series.fillna("").astype(str).str.strip()
    su = s.str.upper()
    out = pd.Series([None] * len(series), index=series.index, dtype=object)
    out = out.mask(su.isin({"K", "A", "B", "C", "O"}), su)
    out = out.mask(
        su.isin(
            {
                "PD",
                "PDO",
                "PROPERTY DAMAGE ONLY",
                "PROPERTY DAMAGE ONLY (NONE INJURED)",
                "NO APPARENT INJURY",
                "NO APPARENT INJURY (O)",
                "NO INJURY",
            }
        ),
        "O",
    )
    # "Non-fatal injury" must not become K
    is_fatal = (
        (su.str.contains("FATAL") | su.str.endswith("(K)") | su.str.contains("KILLED"))
        & ~su.str.contains("NON-FATAL")
        & ~su.str.contains("NONFATAL")
    )
    out = out.mask(is_fatal, "K")
    out = out.mask(
        su.str.contains("SUSPECTED SERIOUS")
        | (su.str.contains("SEVERE") & ~su.str.contains("NON"))
        | su.str.endswith("(A)")
        | (su.str.contains("INCAPACITATING") & ~su.str.contains("NON-INCAPACITATING")),
        "A",
    )
    out = out.mask(
        su.str.contains("NON-INCAPACITATING")
        | su.str.contains("SUSPECTED MINOR")
        | su.str.contains("MINOR INJURY")
        | su.str.endswith("(B)"),
        "B",
    )
    out = out.mask(su.str.contains("POSSIBLE") | su.str.endswith("(C)"), "C")
    out = out.mask(s.eq(""), None)
    return out


def _coords(
    attr_lat: pd.Series,
    attr_lon: pd.Series,
    geom_y: pd.Series,
    geom_x: pd.Series,
) -> tuple[pd.Series, pd.Series]:
    lat = pd.to_numeric(attr_lat, errors="coerce")
    lon = pd.to_numeric(attr_lon, errors="coerce")
    gy = pd.to_numeric(geom_y, errors="coerce")
    gx = pd.to_numeric(geom_x, errors="coerce")
    bad = (
        lat.isna()
        | lon.isna()
        | ((lat == 0) & (lon == 0))
        | (lat.abs() > 90)
        | (lon.abs() > 180)
    )
    lat = lat.mask(bad, gy)
    lon = lon.mask(bad, gx)
    # Final range scrub
    lat = lat.mask((lat.abs() > 90) | lat.isna(), np.nan)
    lon = lon.mask((lon.abs() > 180) | lon.isna(), np.nan)
    return lat, lon


def _in_bbox(state: str, lat: pd.Series, lon: pd.Series) -> pd.Series:
    min_lon, min_lat, max_lon, max_lat = STATE_BBOX[state]
    ok = lat.notna() & lon.notna()
    inside = ok & lon.between(min_lon, max_lon) & lat.between(min_lat, max_lat)
    out = pd.Series(pd.NA, index=lat.index, dtype="boolean")
    out = out.mask(ok, inside)
    return out


def _frame(
    source: str,
    state: str,
    crash_id: pd.Series,
    lat: pd.Series,
    lon: pd.Series,
    crash_ts: pd.Series,
    severity: pd.Series,
    mode: pd.Series,
    wildlife: pd.Series,
) -> pd.DataFrame:
    crash_ts_utc = _ensure_utc(crash_ts)
    wild = wildlife if str(wildlife.dtype) == "boolean" else wildlife.astype("boolean")
    return pd.DataFrame(
        {
            "source": source,
            "state": state,
            "crash_id": crash_id.astype(str),
            "lat": lat,
            "lon": lon,
            "crash_ts": crash_ts_utc,
            "crash_ts_local": _to_local(crash_ts_utc),
            "severity_kabco": severity,
            "mode": mode,
            "wildlife": wild,
            "in_state_bbox": _in_bbox(state, lat, lon),
        },
        columns=NORMALIZED_COLS,
    )


def normalize_me(df: pd.DataFrame) -> pd.DataFrame:
    lat, lon = _coords(
        _series_or_empty(df, "LATITUDE"),
        _series_or_empty(df, "LONGITUDE"),
        _series_or_empty(df, "_geom_y"),
        _series_or_empty(df, "_geom_x"),
    )
    ped = _yn_mask(_series_or_empty(df, "PED_YN"))
    bike = _yn_mask(_series_or_empty(df, "BICYCLE_YN"))
    severity = _kabco_from_series(_series_or_empty(df, "INJURY_LEVEL"))
    wildlife = _wildlife_bool(
        _contains(
            _series_or_empty(df, "TYPE_OF_CRASH_DESCR"),
            ("deer", "moose", "animal", "bear", "turkey", "wildlife"),
        )
    )
    cid = _series_or_empty(df, "CRASH_ID").fillna(_series_or_empty(df, "OBJECTID"))
    ts = _to_ts(_series_or_empty(df, "ACCIDENT_DATE_TIME"))
    missing = ts.isna()
    if missing.any():
        ts = ts.fillna(_to_ts(_series_or_empty(df, "ACCIDENT_DATE")))
    return _frame(
        "MEGIS_MaineDOT_police",
        "ME",
        cid,
        lat,
        lon,
        ts,
        severity,
        _most_vulnerable(ped, bike),
        wildlife,
    )


def normalize_ma(df: pd.DataFrame) -> pd.DataFrame:
    lat, lon = _coords(
        _series_or_empty(df, "LAT"),
        _series_or_empty(df, "LON"),
        _series_or_empty(df, "_geom_y"),
        _series_or_empty(df, "_geom_x"),
    )
    first = _series_or_empty(df, "FIRST_HRMF_EVENT_DESCR").fillna("").astype(str)
    harm = (
        first
        + " "
        + _series_or_empty(df, "MOST_HRMFL_EVT_CL").fillna("").astype(str)
        + " "
        + _series_or_empty(df, "NON_MTRST_TYPE_CL").fillna("").astype(str)
    )
    ped = _contains(harm, ("pedestrian",))
    bike = _contains(harm, ("cyclist", "bicycle", "pedalcycle", "pedal cyclist"))
    severity = _kabco_from_series(_series_or_empty(df, "MAX_INJR_SVRTY_CL"))
    severity = severity.fillna(_kabco_from_series(_series_or_empty(df, "CRASH_SEVERITY_DESCR")))
    # First harmful event only — exclude secondary animal strikes in MOST_HRMFL_EVT_CL.
    wildlife = _wildlife_bool(_contains(first, ("animal", "deer", "moose")))
    cid = _series_or_empty(df, "CRASH_NUMB").fillna(_series_or_empty(df, "OBJECTID"))
    return _frame(
        "MassDOT_IMPACT_police",
        "MA",
        cid,
        lat,
        lon,
        _local_wall_as_utc_to_true_utc(_to_ts(_series_or_empty(df, "CRASH_DATETIME"))),
        severity,
        _most_vulnerable(ped, bike),
        wildlife,
    )


def normalize_ct(df: pd.DataFrame) -> pd.DataFrame:
    # CT exposes WGS84 geometry only (no attribute LAT/LON on this layer)
    lat, lon = _coords(
        pd.Series([np.nan] * len(df), index=df.index),
        pd.Series([np.nan] * len(df), index=df.index),
        _series_or_empty(df, "_geom_y"),
        _series_or_empty(df, "_geom_x"),
    )
    fhe = _series_or_empty(df, "FirstHarmfulEvent")
    ped = _contains(fhe, ("pedestrian",))
    bike = _contains(fhe, ("pedalcycle", "pedalcyclist", "bicycle", "cyclist"))
    severity = _kabco_from_series(_series_or_empty(df, "MostSevereInjury"))
    severity = severity.fillna(_kabco_from_series(_series_or_empty(df, "CrashSeverity")))
    wildlife = _wildlife_bool(_contains(fhe, ("animal", "deer", "moose")))
    cid = _series_or_empty(df, "CrashID").fillna(_series_or_empty(df, "OBJECTID"))
    return _frame(
        "CTDOT_UConn_police",
        "CT",
        cid,
        lat,
        lon,
        _to_ts(_series_or_empty(df, "CrashDate")),
        severity,
        _most_vulnerable(ped, bike),
        wildlife,
    )


def normalize_vt(df: pd.DataFrame) -> pd.DataFrame:
    lat, lon = _coords(
        _series_or_empty(df, "LATITUDE"),
        _series_or_empty(df, "LONGITUDE"),
        _series_or_empty(df, "_geom_y"),
        _series_or_empty(df, "_geom_x"),
    )
    involving = _series_or_empty(df, "Involving")
    ped = _contains(involving, ("pedestrian",))
    bike = _contains(involving, ("bicycle", "bike", "cyclist"))
    injury = _series_or_empty(df, "InjuryType").fillna("").astype(str).str.strip()
    severity = pd.Series([None] * len(df), index=df.index, dtype=object)
    severity = severity.mask(injury.str.casefold().eq("fatal"), "K")
    severity = severity.mask(injury.str.casefold().str.contains("property"), "O")
    animal = _series_or_empty(df, "Animal").fillna("").astype(str).str.strip()
    animal_cf = animal.str.casefold()
    # Wild animals only — Deer/Wild/Moose; exclude Domestic and None/Other.
    wildlife = _wildlife_bool(animal_cf.isin({"deer", "wild", "moose"}))
    cid = _series_or_empty(df, "REPORTNUMBER").fillna(_series_or_empty(df, "OBJECTID"))
    return _frame(
        "VTrans_police",
        "VT",
        cid,
        lat,
        lon,
        _local_wall_as_utc_to_true_utc(_to_ts(_series_or_empty(df, "ACCIDENTDATE"))),
        severity,
        _most_vulnerable(ped, bike),
        wildlife,
    )


def _parse_ri_crash_ts(df: pd.DataFrame) -> pd.Series:
    """RI CrashTime is messy: HHMMSS digits and H:MM AM/PM. Parse as local wall time.

    Bulk pd.to_datetime on mixed formats drops AM/PM, so we never rely on it here.
    Returns true UTC after localizing America/New_York wall times.
    """
    date_v = _series_or_empty(df, "CrashDate").fillna("").astype(str).str.strip()
    time_v = _series_or_empty(df, "CrashTime").fillna("").astype(str).str.strip()
    # Parse date as naive calendar day (source CrashDate is local civil date).
    date_ts = pd.to_datetime(date_v, errors="coerce")

    digits = time_v.str.replace(r"\D", "", regex=True)
    dlen = digits.str.len()
    upper = time_v.str.upper()
    has_pm = upper.str.contains(r"\bPM\b", regex=True, na=False)
    has_am = upper.str.contains(r"\bAM\b", regex=True, na=False)

    def _ints(s: pd.Series) -> pd.Series:
        return pd.to_numeric(s, errors="coerce").astype("Int64")

    hh = pd.Series(pd.NA, index=df.index, dtype="Int64")
    mm = pd.Series(pd.NA, index=df.index, dtype="Int64")
    ss = pd.Series(0, index=df.index, dtype="Int64")

    m6 = dlen >= 6
    hh = hh.mask(m6, _ints(digits.str.slice(0, 2)))
    mm = mm.mask(m6, _ints(digits.str.slice(2, 4)))
    ss = ss.mask(m6, _ints(digits.str.slice(4, 6)))

    m5 = dlen.eq(5)  # HMMSS
    hh = hh.mask(m5, _ints(digits.str.slice(0, 1)))
    mm = mm.mask(m5, _ints(digits.str.slice(1, 3)))
    ss = ss.mask(m5, _ints(digits.str.slice(3, 5)))

    m4 = dlen.eq(4)  # HHMM or H:MM with leading 0 already in digits
    hh = hh.mask(m4, _ints(digits.str.slice(0, 2)))
    mm = mm.mask(m4, _ints(digits.str.slice(2, 4)))

    m3 = dlen.eq(3)  # HMM
    hh = hh.mask(m3, _ints(digits.str.slice(0, 1)))
    mm = mm.mask(m3, _ints(digits.str.slice(1, 3)))

    m12 = dlen.isin([1, 2])
    hh = hh.mask(m12, _ints(digits))
    mm = mm.mask(m12, 0)

    # 12-hour clock with AM/PM
    hh12 = has_am | has_pm
    hh = hh.mask(hh12 & has_pm & hh.eq(12), 12)
    hh = hh.mask(hh12 & has_pm & hh.ne(12) & hh.between(1, 11), hh + 12)
    hh = hh.mask(hh12 & has_am & hh.eq(12), 0)

    valid = (
        date_ts.notna()
        & time_v.ne("")
        & hh.notna()
        & mm.notna()
        & hh.between(0, 23)
        & mm.between(0, 59)
        & ss.fillna(0).between(0, 59)
    )
    wall = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns]")
    if valid.any():
        delta = (
            pd.to_timedelta(hh.fillna(0).astype(int), unit="h")
            + pd.to_timedelta(mm.fillna(0).astype(int), unit="m")
            + pd.to_timedelta(ss.fillna(0).astype(int), unit="s")
        )
        wall = wall.mask(valid, date_ts.dt.normalize() + delta)

    date_only = wall.isna() & date_ts.notna()
    wall = wall.mask(date_only, date_ts.dt.normalize())
    if wall.isna().any():
        report = _to_ts(_series_or_empty(df, "ReportDate"))
        # ReportDate from ArcGIS is epoch-based; treat its wall components as local too.
        report_wall = _ensure_utc(report).dt.tz_localize(None)
        wall = wall.fillna(report_wall)

    local = wall.dt.tz_localize(
        LOCAL_TZ,
        ambiguous=True,
        nonexistent="shift_forward",
    )
    return local.dt.tz_convert("UTC")


def normalize_ri(df: pd.DataFrame) -> pd.DataFrame:
    lat, lon = _coords(
        _series_or_empty(df, "Latitude"),
        _series_or_empty(df, "Longitude"),
        _series_or_empty(df, "_geom_y"),
        _series_or_empty(df, "_geom_x"),
    )
    ped = _yn_mask(_series_or_empty(df, "Pedestrian_Involved_Crash"))
    bike = _yn_mask(_series_or_empty(df, "Bicycle_Involved_Crash"))
    severity = _kabco_from_series(_series_or_empty(df, "Crash_Type"))
    severity = severity.fillna(_kabco_from_series(_series_or_empty(df, "Crash_Severity")))
    cid = (
        _series_or_empty(df, "CrashReportID_Text")
        .fillna(_series_or_empty(df, "CrashReportId"))
        .fillna(_series_or_empty(df, "OBJECTID"))
    )
    # RI has no animal / wildlife field — leave null rather than inventing false.
    wildlife = pd.Series(pd.NA, index=df.index, dtype="boolean")
    return _frame(
        "RIDOT_VHB_police",
        "RI",
        cid,
        lat,
        lon,
        _parse_ri_crash_ts(df),
        severity,
        _most_vulnerable(ped, bike),
        wildlife,
    )


SOURCES: dict[str, dict[str, Any]] = {
    "ME": {
        "state": "ME",
        "name": "Maine",
        "urls": [
            "https://services1.arcgis.com/RbMX0mRVOFNTdLzd/arcgis/rest/services/Crashes_Attributes_10_Year_and_Current_Year_Test_View/FeatureServer/44"
        ],
        "normalize": normalize_me,
        "page_size": 2000,
    },
    "MA": {
        "state": "MA",
        "name": "Massachusetts",
        # 2023 service is published as ..._2023v (not ..._2023)
        "urls": [
            f"https://gis.crashdata.dot.mass.gov/arcgis/rest/services/MassDOT/MASSDOT_ODP_OPEN_{y}/FeatureServer/0"
            for y in (2021, 2022, "2023v", 2024, 2025, 2026)
        ],
        "normalize": normalize_ma,
        "page_size": 2000,
    },
    "CT": {
        "state": "CT",
        "name": "Connecticut",
        "urls": [
            "https://gis.cti.uconn.edu/arcgis/rest/services/Crash_Dashboards/ConnecticutCrash/FeatureServer/0"
        ],
        "normalize": normalize_ct,
        "page_size": 2000,
    },
    "VT": {
        "state": "VT",
        "name": "Vermont",
        "urls": [
            "https://services1.arcgis.com/NXmBVyW5TaiCXqFs/arcgis/rest/services/CrashPQT/FeatureServer/0"
        ],
        "normalize": normalize_vt,
        "page_size": 2000,
    },
    "RI": {
        "state": "RI",
        "name": "Rhode Island",
        "urls": [
            "https://services1.arcgis.com/9lDFdeC4JIBgML6L/arcgis/rest/services/RIDOT_KABCO_Crashes/FeatureServer/0"
        ],
        "normalize": normalize_ri,
        "page_size": 2000,
    },
}

NH_NOTE = (
    "New Hampshire has no public statewide crash-level GIS layer. "
    "Fallback: NHTSA FARS fatal-only (STATE=33). No data fetched."
)
