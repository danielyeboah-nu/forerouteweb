import json

import pandas as pd
import pyarrow.parquet as pq

from .config import DATA_DIR, STATES


def _path(layer: str, state: str):
    if state not in STATES:
        raise ValueError(f"unknown state {state!r}")
    return DATA_DIR / layer / f"{state.lower()}_crashes.parquet"


def _check_not_lfs_pointer(path):
    with open(path, "rb") as f:
        if f.read(40).startswith(b"version https://git-lfs"):
            raise RuntimeError(f"{path} is a Git LFS pointer; run `git lfs pull` first")


def schema_names(layer: str, state: str) -> list[str]:
    path = _path(layer, state)
    _check_not_lfs_pointer(path)
    return list(pq.read_schema(path).names)


def row_count(layer: str, state: str) -> int:
    path = _path(layer, state)
    _check_not_lfs_pointer(path)
    return pq.ParquetFile(path).metadata.num_rows


def load(layer: str, state: str, columns=None) -> pd.DataFrame:
    path = _path(layer, state)
    _check_not_lfs_pointer(path)
    if columns is not None:
        available = set(schema_names(layer, state))
        columns = [c for c in columns if c in available]
        if not columns:
            return pd.DataFrame()
    return pd.read_parquet(path, columns=columns)


def load_normalized(state: str, columns=None) -> pd.DataFrame:
    return load("normalized", state, columns)


def load_raw(state: str, columns=None) -> pd.DataFrame:
    return load("raw", state, columns)


def load_joined(state: str, raw_columns, norm_columns=("crash_ts",)) -> pd.DataFrame:
    """Raw fields next to normalized ones. PR #1 writes both layers row-aligned.

    Unknown column names are skipped so a follow-up that adds `crash_ts_local`
    can be requested before it exists.
    """
    raw = load_raw(state, list(raw_columns))
    norm = load_normalized(state, list(norm_columns))
    if len(raw) != len(norm):
        raise RuntimeError(f"{state}: raw {len(raw)} rows vs normalized {len(norm)}")
    return pd.concat([raw.reset_index(drop=True), norm.reset_index(drop=True)], axis=1)


def validation_report() -> dict:
    return json.loads((DATA_DIR / "meta" / "validation_report.json").read_text())


def download_summary() -> dict:
    return json.loads((DATA_DIR / "meta" / "download_summary.json").read_text())
