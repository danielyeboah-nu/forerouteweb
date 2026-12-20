"""Training-input filter steps, each logged with the row count after it (dataset card, plan acceptance 4)."""
import pandas as pd

from . import loaders, states
from .config import WINDOW
from .timestamps import attach_times

DEDUP_KEYS = ["crash_id", "crash_ts", "lat", "lon"]


def _raw_cols(state: str) -> list[str]:
    spec = states.SPECS[state]
    cols = list(spec.animal_cols) + list(spec.local_hour_cols)
    if spec.coarse_severity_col:
        cols.append(spec.coarse_severity_col)
    if state == "VT":
        cols.append("DayNight")
    return list(dict.fromkeys(cols))


def load_state_frame(state: str) -> pd.DataFrame:
    spec = states.SPECS[state]
    raw_cols = _raw_cols(state)
    norm = loaders.load_normalized(state)
    raw = loaders.load_raw(state, raw_cols) if raw_cols else pd.DataFrame(index=norm.index)
    df = attach_times(norm, state, raw)
    df["severity"] = states.severity(state, norm, raw)
    df["animal_class"] = spec.animal(raw) if raw_cols or state == "RI" else "not_recorded"
    return df


def run(state: str, df: pd.DataFrame):
    steps = [("pr1_rows", len(df))]

    def keep(name, mask):
        nonlocal df
        df = df[mask.fillna(False)]
        steps.append((name, len(df)))

    keep("non_null_timestamp", df["crash_ts"].notna())
    d = df["local_ts"].dt.tz_localize(None)
    keep("in_window_2021_2025_local", (d >= pd.Timestamp(WINDOW[0])) & (d < pd.Timestamp(WINDOW[1]) + pd.Timedelta(days=1)))
    keep("non_null_coords", df["lat"].notna() & df["lon"].notna())
    keep("in_state_bbox", df["in_state_bbox"].astype("boolean"))
    keep("dedup_exact", ~df.duplicated(DEDUP_KEYS))
    lt = df["local_ts"].dt.tz_localize(None)
    keep("time_known", ~((lt.dt.hour == 0) & (lt.dt.minute == 0) & (lt.dt.second == 0)))  # exact midnight = date-only record
    return df, steps
