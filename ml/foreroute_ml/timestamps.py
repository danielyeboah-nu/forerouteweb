"""Convert PR #1 crash_ts to local / true UTC, detecting whether a snapshot is already corrected.

A follow-up PR makes MA, VT and RI true UTC and adds `crash_ts_local`. This module
works on e841c8c (mixed basis) and on that later snapshot. It never assumes a
state's basis from a table: it reads `crash_ts_local` if present, otherwise
probes the source's own local-hour (or VT DayNight) field.
"""
from __future__ import annotations

import pandas as pd

from .config import LOCAL_TZ
from .states import LOCAL_AS_UTC, SPECS, UTC

_MAJORITY = 0.9


def is_dst(ts_as_utc: pd.Series) -> pd.Series:
    """DST flag obtained by treating `ts_as_utc` as a true UTC instant."""
    local = ts_as_utc.dt.tz_convert(LOCAL_TZ)
    return (local.dt.tz_localize(None) - ts_as_utc.dt.tz_convert("UTC").dt.tz_localize(None)) == pd.Timedelta(hours=-4)


def to_local(crash_ts: pd.Series, basis: str) -> pd.Series:
    """Return tz-aware America/New_York wall time.

    For LOCAL_AS_UTC the clock reading is already local: drop the label and localize.
    Fall-back duplicates resolve to standard time; spring-forward gaps shift forward.
    """
    if basis == UTC:
        return crash_ts.dt.tz_convert(LOCAL_TZ)
    if basis == LOCAL_AS_UTC:
        naive = crash_ts.dt.tz_convert("UTC").dt.tz_localize(None)
        return naive.dt.tz_localize(LOCAL_TZ, ambiguous=False, nonexistent="shift_forward")
    raise ValueError(basis)


def corrected_utc(crash_ts: pd.Series, basis: str) -> pd.Series:
    return to_local(crash_ts, basis).dt.tz_convert("UTC")


def as_local(series: pd.Series) -> pd.Series:
    """Normalize a crash_ts_local column to America/New_York."""
    s = pd.to_datetime(series, errors="coerce")
    if getattr(s.dt, "tz", None) is None:
        return s.dt.tz_localize(LOCAL_TZ, ambiguous=False, nonexistent="shift_forward")
    return s.dt.tz_convert(LOCAL_TZ)


def _offset_basis(crash_ts: pd.Series, local_hour: pd.Series, state: str) -> str:
    ok = crash_ts.notna() & local_hour.notna()
    if int(ok.sum()) < 20:
        raise RuntimeError(f"{state}: too few rows to detect timestamp basis")
    off = (crash_ts[ok].dt.hour - local_hour[ok].astype(int)) % 24
    n = int(ok.sum())
    zero = int((off == 0).sum()) / n
    four_five = int(off.isin([4, 5]).sum()) / n
    if zero >= _MAJORITY:
        return LOCAL_AS_UTC
    if four_five >= _MAJORITY:
        return UTC
    raise RuntimeError(
        f"{state}: ambiguous timestamp basis "
        f"(0h={zero:.1%}, 4-5h={four_five:.1%}, n={n})"
    )


def _vt_daynight_basis(crash_ts: pd.Series, daynight: pd.Series) -> str:
    """Jun-Jul 07-08 is daytime on a local clock, still night if the label is UTC (03-04 EDT)."""
    dn = daynight.fillna("").astype(str).str.strip().str.casefold()
    m = crash_ts.notna() & crash_ts.dt.month.isin([6, 7]) & dn.isin(["day", "night"])
    morning = m & crash_ts.dt.hour.isin([7, 8])
    n = int(morning.sum())
    if n < 20:
        raise RuntimeError(f"VT: too few Jun-Jul 07-08 DayNight rows to detect timestamp basis ({n})")
    day_share = float((dn[morning] == "day").mean())
    if day_share >= _MAJORITY:
        return LOCAL_AS_UTC
    if day_share <= 1 - _MAJORITY:
        return UTC
    raise RuntimeError(f"VT: ambiguous DayNight day-share at labelled 07-08 in Jun-Jul ({day_share:.1%}, n={n})")


def detect_ts_basis(
    state: str,
    crash_ts: pd.Series,
    raw: pd.DataFrame | None = None,
    has_crash_ts_local: bool = False,
) -> str:
    """Return UTC or LOCAL_AS_UTC for this state's current files."""
    if has_crash_ts_local:
        return UTC
    spec = SPECS[state]
    if spec.local_hour is not None:
        if raw is None:
            raise ValueError(f"{state}: raw fields required to detect timestamp basis")
        return _offset_basis(crash_ts, spec.local_hour(raw), state)
    if state == "VT":
        if raw is None or "DayNight" not in raw.columns:
            raise ValueError("VT: DayNight is required to detect timestamp basis")
        return _vt_daynight_basis(crash_ts, raw["DayNight"])
    raise ValueError(f"{state}: no probe field for timestamp basis")


def attach_times(norm: pd.DataFrame, state: str, raw: pd.DataFrame | None = None) -> pd.DataFrame:
    """Add local_ts, utc_ts and ts_basis. Safe to run before or after the timestamp fix PR."""
    out = norm.copy()
    has_local = "crash_ts_local" in out.columns
    basis = detect_ts_basis(state, out["crash_ts"], raw, has_crash_ts_local=has_local)
    if has_local:
        out["local_ts"] = as_local(out["crash_ts_local"])
        ts = pd.to_datetime(out["crash_ts"], utc=True, errors="coerce")
        out["utc_ts"] = ts.dt.tz_convert("UTC") if getattr(ts.dt, "tz", None) is not None else ts.dt.tz_localize("UTC")
    else:
        out["local_ts"] = to_local(out["crash_ts"], basis)
        out["utc_ts"] = out["local_ts"].dt.tz_convert("UTC")
    out.attrs["ts_basis"] = basis
    return out
