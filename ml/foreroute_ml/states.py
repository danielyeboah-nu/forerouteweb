"""Per-state raw-field readers used by the audit and the dataset build.

Each reader takes the raw PR #1 frame and returns a Series aligned to it.
"""
from dataclasses import dataclass
from typing import Callable, Optional

import pandas as pd

UTC = "utc"
LOCAL_AS_UTC = "local_as_utc"  # local wall-clock time stored with a UTC label

SEVERITY_LEVELS = ("K", "A", "B", "C", "I", "O", "U")  # I = injury of unknown level, U = unknown

ANIMAL_CLASSES = ("deer", "moose", "other_wild", "animal_other", "domestic", "none", "not_recorded")


def _hour_from_12h(s: pd.Series, fmt: str) -> pd.Series:
    return pd.to_datetime(s, format=fmt, errors="coerce").dt.hour

def _ri_local_hour(df: pd.DataFrame) -> pd.Series:
    """Hour-of-day from RIDOT CrashTime (HHMMSS digits or H:MM AM/PM)."""
    time_v = df["CrashTime"].fillna("").astype(str).str.strip()
    digits = time_v.str.replace(r"\D", "", regex=True)
    dlen = digits.str.len()
    hh = pd.Series(pd.NA, index=df.index, dtype="Int64")
    num = lambda start, end: pd.to_numeric(digits.str.slice(start, end), errors="coerce")
    hh = hh.mask(dlen >= 6, num(0, 2))
    hh = hh.mask(dlen.eq(5), num(0, 1))
    hh = hh.mask(dlen.eq(4), num(0, 2))
    hh = hh.mask(dlen.eq(3), num(0, 1))
    hh = hh.mask(dlen.isin([1, 2]), pd.to_numeric(digits, errors="coerce"))
    upper = time_v.str.upper()
    has_pm = upper.str.contains(r"\bPM\b", regex=True, na=False)
    has_am = upper.str.contains(r"\bAM\b", regex=True, na=False)
    hh12 = has_am | has_pm
    hh = hh.mask(hh12 & has_pm & hh.eq(12), 12)
    hh = hh.mask(hh12 & has_pm & hh.ne(12) & hh.between(1, 11), hh + 12)
    hh = hh.mask(hh12 & has_am & hh.eq(12), 0)
    return hh.where(hh.between(0, 23))




def _coarse_severity(s: pd.Series) -> pd.Series:
    t = s.fillna("").astype(str).str.casefold()
    fatal = (t.str.contains("fatal") & ~t.str.contains("non-fatal")) | t.str.contains("kill")
    out = pd.Series("U", index=s.index, dtype=object)
    out = out.mask(t.str.contains("injury"), "I")
    out = out.mask(t.str.contains("property damage"), "O")
    return out.mask(fatal, "K")


def _map(s: pd.Series, table: dict, default: str) -> pd.Series:
    return s.map(table).fillna(default).astype(object)


@dataclass(frozen=True)
class StateSpec:
    code: str
    ts_basis: str  # basis observed on e841c8c; runtime detects, does not use this
    ts_evidence: str
    local_hour_cols: tuple
    local_hour: Optional[Callable[[pd.DataFrame], pd.Series]]
    coarse_severity_col: Optional[str]
    animal_cols: tuple
    animal: Callable[[pd.DataFrame], pd.Series]


SPECS = {
    "ME": StateSpec(
        code="ME",
        ts_basis=UTC,
        ts_evidence="ACCIDENT_HOUR (local) vs crash_ts hour: offset 4 h in DST, 5 h otherwise",
        local_hour_cols=("ACCIDENT_HOUR",),
        local_hour=lambda r: pd.to_numeric(r["ACCIDENT_HOUR"], errors="coerce"),
        coarse_severity_col=None,
        animal_cols=("TYPE_OF_CRASH_DESCR",),
        animal=lambda r: _map(
            r["TYPE_OF_CRASH_DESCR"],
            {"Deer": "deer", "Moose": "moose", "Bear": "other_wild", "Turkey": "other_wild",
             "All Other Animal": "animal_other"},
            "none",
        ),
    ),
    "MA": StateSpec(
        code="MA",
        ts_basis=LOCAL_AS_UTC,
        ts_evidence="CRASH_TIME_2 (local 12 h text) equals crash_ts hour with 0 h offset year-round",
        local_hour_cols=("CRASH_TIME_2",),
        local_hour=lambda r: _hour_from_12h(r["CRASH_TIME_2"], "%I:%M %p"),
        coarse_severity_col="CRASH_SEVERITY_DESCR",
        animal_cols=("FIRST_HRMF_EVENT_DESCR",),
        animal=lambda r: _map(
            r["FIRST_HRMF_EVENT_DESCR"],
            {"Collision with animal - deer": "deer", "Collision with animal - other": "animal_other"},
            "none",
        ),
    ),
    "CT": StateSpec(
        code="CT",
        ts_basis=UTC,
        ts_evidence="CrashTimeHour (local) vs crash_ts hour: offset 4 h in DST, 5 h otherwise",
        local_hour_cols=("CrashTimeHour",),
        local_hour=lambda r: pd.to_numeric(r["CrashTimeHour"], errors="coerce"),
        coarse_severity_col="CrashSeverity",
        animal_cols=("FirstHarmfulEvent",),
        animal=lambda r: _map(
            r["FirstHarmfulEvent"],
            {"Deer": "deer", "Animal Other Than Deer (live)": "animal_other"},
            "none",
        ),
    ),
    "VT": StateSpec(
        code="VT",
        ts_basis=LOCAL_AS_UTC,
        ts_evidence="no local-hour field; DayNight flips exactly at crash_ts hours 06/19 in Jun-Jul and the hourly peak is 15-17",
        local_hour_cols=(),
        local_hour=None,
        coarse_severity_col="InjuryType",
        animal_cols=("Animal",),
        animal=lambda r: _map(
            r["Animal"],
            {"Deer": "deer", "Moose": "moose", "Wild": "other_wild", "Domestic": "domestic", "None/Other": "none"},
            "none",
        ),
    ),
    "RI": StateSpec(
        code="RI",
        ts_basis=LOCAL_AS_UTC,
        ts_evidence="PR #1 builds crash_ts from CrashDate + CrashTime text and labels it UTC with no offset",
        local_hour_cols=("CrashTime",),
        local_hour=_ri_local_hour,
        coarse_severity_col=None,
        animal_cols=(),
        animal=lambda r: pd.Series("not_recorded", index=r.index, dtype=object),
    ),
}


def severity(state: str, norm: pd.DataFrame, raw: Optional[pd.DataFrame] = None) -> pd.Series:
    """KABCO from normalized data, with the coarse raw field filling what it can (VT Injury -> I)."""
    out = norm["severity_kabco"].astype(object).where(norm["severity_kabco"].notna(), None)
    col = SPECS[state].coarse_severity_col
    if col and raw is not None:
        coarse = _coarse_severity(raw[col])
        out = out.where(out.notna(), coarse)
    return out.fillna("U")
