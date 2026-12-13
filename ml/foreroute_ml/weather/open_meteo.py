"""Grid-cached Open-Meteo archive lookups in CONTRACT.md units.

Repeated cell/hour pairs are served from a local Parquet cache. A failed or
missing hour stays NaN; values are not invented. Visibility uses the contract
default of 10 km only when that hour was returned and the sensor value is null.
"""
from __future__ import annotations

import time
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from ..schema import PRECIP_TYPES, WEATHER_FEATURES

ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
HOURLY_FIELDS = (
    "temperature_2m",
    "dew_point_2m",
    "relative_humidity_2m",
    "wind_speed_10m",
    "visibility",
    "precipitation",
    "weather_code",
    "rain",
    "snowfall",
)
CACHE_SCHEMA = "v1"
DEFAULT_GRID_DEG = 0.1
DEFAULT_ATTEMPTS = 5

_SNOW_CODES = np.array([71, 73, 75, 77, 85, 86])
_FREEZING_RAIN_CODES = np.array([66, 67])
_SLEET_CODES = np.array([56, 57])


def snap_grid(lat, lon, deg: float = DEFAULT_GRID_DEG):
    """Snap coordinates to the center of a `deg` cell (stable for negatives)."""
    lat_a = np.asarray(lat, dtype=float)
    lon_a = np.asarray(lon, dtype=float)

    def _one(values):
        return np.round(np.floor(values / deg) * deg + deg / 2.0, 6)

    return _one(lat_a), _one(lon_a)


def precipitation_type_from_wmo(code, rain_mm=None, snowfall_cm=None):
    """Map one WMO weather code plus amounts onto the wire enum.

    Snow wins over freezing rain, sleet, and rain. WMO fog codes 45/48 map to
    ``none`` (fog is carried by ``visibility``). A null code with no positive
    amount stays missing (None), not ``none``.
    """
    rain = 0.0 if rain_mm is None or (isinstance(rain_mm, float) and np.isnan(rain_mm)) else float(rain_mm)
    snow = 0.0 if snowfall_cm is None or (isinstance(snowfall_cm, float) and np.isnan(snowfall_cm)) else float(snowfall_cm)
    if code is None or (isinstance(code, float) and np.isnan(code)):
        if snow > 0:
            return "snow"
        if rain > 0:
            return "rain"
        return None
    mapped = _types_from_arrays(np.array([code], dtype=float), np.array([rain]), np.array([snow]))
    return mapped[0]


def _types_from_arrays(codes, rain, snow) -> np.ndarray:
    codes = np.asarray(codes, dtype=float)
    rain = np.nan_to_num(np.asarray(rain, dtype=float), nan=0.0)
    snow = np.nan_to_num(np.asarray(snow, dtype=float), nan=0.0)
    missing = np.isnan(codes)
    c = np.nan_to_num(codes, nan=-1).astype(int)
    out = np.array(["none"] * len(c), dtype=object)
    # Fog codes stay "none"; continuous visibility already captures fog.
    rain_m = ((c >= 51) & (c <= 65)) | ((c >= 80) & (c <= 82)) | (rain > 0)
    sleet = np.isin(c, _SLEET_CODES)
    freezing = np.isin(c, _FREEZING_RAIN_CODES)
    snow_m = np.isin(c, _SNOW_CODES) | (snow > 0)
    out[rain_m] = "rain"
    out[sleet] = "sleet"
    out[freezing] = "freezingRain"
    out[snow_m] = "snow"
    out[missing & (snow <= 0) & (rain <= 0)] = None
    out[missing & (rain > 0) & (snow <= 0)] = "rain"
    out[missing & (snow > 0)] = "snow"
    return out


def map_hourly_frame(raw: pd.DataFrame) -> pd.DataFrame:
    """Open-Meteo hourly JSON table → wire columns.

    ``precipitation`` is already mm per hour (liquid-equivalent). Visibility
    is meters → km, and a null visibility on a returned hour becomes 10 km.
    """
    if raw is None or raw.empty or "time" not in raw.columns:
        return pd.DataFrame(columns=["time", *WEATHER_FEATURES])
    out = pd.DataFrame()
    out["time"] = pd.to_datetime(raw["time"], utc=True)
    out["temperature"] = pd.to_numeric(raw.get("temperature_2m"), errors="coerce")
    out["dew_point"] = pd.to_numeric(raw.get("dew_point_2m"), errors="coerce")
    out["humidity"] = pd.to_numeric(raw.get("relative_humidity_2m"), errors="coerce")
    out["wind_speed"] = pd.to_numeric(raw.get("wind_speed_10m"), errors="coerce")
    vis_m = pd.to_numeric(raw.get("visibility"), errors="coerce")
    out["visibility"] = vis_m / 1000.0
    out.loc[vis_m.isna(), "visibility"] = 10.0
    out["precipitation_intensity"] = pd.to_numeric(raw.get("precipitation"), errors="coerce")
    codes = pd.to_numeric(raw.get("weather_code"), errors="coerce")
    rain = pd.to_numeric(raw["rain"], errors="coerce") if "rain" in raw.columns else np.zeros(len(raw))
    snow = pd.to_numeric(raw["snowfall"], errors="coerce") if "snowfall" in raw.columns else np.zeros(len(raw))
    out["precipitation_type"] = _types_from_arrays(codes.to_numpy(), np.asarray(rain, dtype=float), np.asarray(snow, dtype=float))
    # Wire order: temperature, precipitation_type, intensity, wind, visibility, humidity, dew_point.
    ordered = ["time", *WEATHER_FEATURES]
    return out[ordered]


def month_chunks(start: date, end: date) -> list[tuple[date, date]]:
    if end < start:
        raise ValueError("end before start")
    chunks = []
    cursor = date(start.year, start.month, 1)
    while cursor <= end:
        if cursor.month == 12:
            nxt = date(cursor.year + 1, 1, 1)
        else:
            nxt = date(cursor.year, cursor.month + 1, 1)
        chunk_start = max(start, cursor)
        chunk_end = min(end, nxt - timedelta(days=1))
        chunks.append((chunk_start, chunk_end))
        cursor = nxt
    return chunks


def _cache_path(cache_dir: Path, lat: float, lon: float, start: date, end: date) -> Path:
    name = f"om_{CACHE_SCHEMA}_{lat:.4f}_{lon:.4f}_{start.isoformat()}_{end.isoformat()}.parquet"
    return cache_dir / name


def _sleep_default(seconds: float) -> None:
    time.sleep(seconds)


class OpenMeteoWeatherEnricher:
    """Attach archive weather. ``cache_only`` never calls the network."""

    name = "open-meteo"
    source = (
        "Open-Meteo archive (temperature_2m, dew_point_2m, relative_humidity_2m, "
        "wind_speed_10m km/h, visibility m→km, precipitation mm/h, weather_code)"
    )

    def __init__(
        self,
        api_url: str | None = None,
        cache_dir: str | Path | None = None,
        grid_deg: float = DEFAULT_GRID_DEG,
        cache_only: bool = False,
        session: requests.Session | None = None,
        sleeper=None,
        max_attempts: int = DEFAULT_ATTEMPTS,
        timeout: float = 60.0,
    ):
        self.api_url = api_url or ARCHIVE_URL
        self.cache_dir = Path(cache_dir) if cache_dir else None
        self.grid_deg = float(grid_deg)
        self.cache_only = bool(cache_only)
        self.session = session
        self.sleeper = sleeper or _sleep_default
        self.max_attempts = max_attempts
        self.timeout = timeout
        self.fetch_errors: list[dict] = []
        self.http_calls = 0

    def attach(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        n = len(out)
        for col in ("temperature", "precipitation_intensity", "wind_speed", "visibility", "humidity", "dew_point"):
            out[col] = np.nan
        out["precipitation_type"] = np.array([None] * n, dtype=object)
        out["weather_source"] = self.name
        if n == 0 or "lat" not in out.columns or "utc_ts" not in out.columns:
            return out
        lat = pd.to_numeric(out["lat"], errors="coerce").to_numpy()
        lon = pd.to_numeric(out["lon"], errors="coerce").to_numpy()
        hour = pd.to_datetime(out["utc_ts"], utc=True).dt.floor("h")
        cell_lat, cell_lon = snap_grid(lat, lon, self.grid_deg)
        keys = pd.DataFrame({"cell_lat": cell_lat, "cell_lon": cell_lon, "hour": hour, "_row": np.arange(n)})
        parts = []
        grouped = keys.dropna(subset=["cell_lat", "cell_lon", "hour"]).groupby(["cell_lat", "cell_lon"], sort=False)
        for (cla, clo), grp in grouped:
            start = grp["hour"].min().date()
            end = grp["hour"].max().date()
            part = self._load_cell(float(cla), float(clo), start, end)
            if part is None or part.empty:
                continue
            part = part.copy()
            part["cell_lat"] = float(cla)
            part["cell_lon"] = float(clo)
            part["hour"] = pd.to_datetime(part["time"], utc=True).dt.floor("h")
            parts.append(part)
        if not parts:
            return out
        wx = pd.concat(parts, ignore_index=True)
        wx = wx.drop_duplicates(["cell_lat", "cell_lon", "hour"], keep="first")
        merged = keys.merge(wx, on=["cell_lat", "cell_lon", "hour"], how="left")
        merged = merged.drop_duplicates("_row", keep="first")
        pos = merged["_row"].to_numpy()
        for col in ("temperature", "precipitation_intensity", "wind_speed", "visibility", "humidity", "dew_point"):
            values = out[col].to_numpy(dtype=float)
            incoming = pd.to_numeric(merged[col], errors="coerce").to_numpy(dtype=float)
            have = np.isfinite(incoming)
            values[pos[have]] = incoming[have]
            out[col] = values
        ptype = out["precipitation_type"].to_numpy(dtype=object)
        incoming_t = merged["precipitation_type"].to_numpy(dtype=object)
        have_t = pd.notna(incoming_t)
        ptype[pos[have_t]] = incoming_t[have_t]
        out["precipitation_type"] = ptype
        unknown = set(pd.unique(ptype[pd.notna(ptype)])) - set(PRECIP_TYPES)
        if unknown:
            self.fetch_errors.append({"unexpected_precip_types": sorted(unknown)})
        return out

    def _load_cell(self, lat: float, lon: float, start: date, end: date) -> pd.DataFrame:
        frames = []
        for chunk_start, chunk_end in month_chunks(start, end):
            frame = self._load_chunk(lat, lon, chunk_start, chunk_end)
            if frame is not None and not frame.empty:
                frames.append(frame)
        if not frames:
            return pd.DataFrame(columns=["time", *WEATHER_FEATURES])
        return pd.concat(frames, ignore_index=True)

    def _load_chunk(self, lat: float, lon: float, start: date, end: date) -> pd.DataFrame | None:
        path = None
        if self.cache_dir is not None:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            path = _cache_path(self.cache_dir, lat, lon, start, end)
            if path.exists():
                return pd.read_parquet(path)
        if self.cache_only:
            return None
        raw = self._fetch(lat, lon, start, end)
        if raw is None:
            return None
        mapped = map_hourly_frame(raw)
        if path is not None:
            mapped.to_parquet(path, index=False)
        return mapped

    def _fetch(self, lat: float, lon: float, start: date, end: date) -> pd.DataFrame | None:
        params = {
            "latitude": f"{lat:.4f}",
            "longitude": f"{lon:.4f}",
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "hourly": ",".join(HOURLY_FIELDS),
            "wind_speed_unit": "kmh",
            "precipitation_unit": "mm",
            "timezone": "UTC",
        }
        session = self.session or requests.Session()
        last_error = "unavailable"
        for attempt in range(self.max_attempts):
            try:
                self.http_calls += 1
                response = session.get(
                    self.api_url,
                    params=params,
                    timeout=self.timeout,
                    headers={"User-Agent": "foreroute-ne-dataset/0.3"},
                )
            except requests.RequestException as exc:
                last_error = repr(exc)
                self.sleeper(min(30.0, 2**attempt))
                continue
            if response.status_code == 200:
                payload = response.json()
                hourly = payload.get("hourly") or {}
                if not hourly.get("time"):
                    return pd.DataFrame()
                return pd.DataFrame(hourly)
            if response.status_code == 429 or response.status_code >= 500:
                retry_after = response.headers.get("Retry-After")
                try:
                    delay = float(retry_after) if retry_after else min(30.0, 2**attempt)
                except ValueError:
                    delay = min(30.0, 2**attempt)
                last_error = f"HTTP {response.status_code}"
                self.sleeper(delay)
                continue
            last_error = f"HTTP {response.status_code}"
            break
        self.fetch_errors.append(
            {"lat": lat, "lon": lon, "start": start.isoformat(), "end": end.isoformat(), "error": last_error}
        )
        return None

