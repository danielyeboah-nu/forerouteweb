"""Weather attachment. Live Open-Meteo is optional; null enricher is deterministic offline."""
from __future__ import annotations

from typing import Protocol

import pandas as pd

WEATHER_COLS = (
    "temperature",
    "precipitation_type",
    "precipitation_intensity",
    "wind_speed",
    "visibility",
    "humidity",
    "dew_point",
)


class WeatherEnricher(Protocol):
    name: str
    source: str

    def attach(self, df: pd.DataFrame) -> pd.DataFrame: ...


class NullWeatherEnricher:
    """Offline placeholder: leaves weather null so builds work without API keys."""

    name = "null"
    source = "none (offline placeholder; Open-Meteo archive planned for FR-6 fetch budget)"

    def attach(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        for c in WEATHER_COLS:
            if c not in out.columns:
                out[c] = pd.NA
        out["weather_source"] = self.name
        return out


class OpenMeteoWeatherEnricher:
    """Stub for bulk Open-Meteo archive fetches (grid cell × date). Not called offline."""

    name = "open_meteo_archive"
    source = "Open-Meteo Historical Weather API (temperature_2m, precipitation, wind_speed_10m, visibility, relative_humidity_2m, dew_point_2m)"

    def __init__(self, api_url: str | None = None):
        self.api_url = api_url or "https://archive-api.open-meteo.com/v1/archive"

    def attach(self, df: pd.DataFrame) -> pd.DataFrame:
        raise NotImplementedError(
            "Live Open-Meteo bulk fetch is deferred; use NullWeatherEnricher for offline builds"
        )


def get_weather_enricher(name: str = "null") -> WeatherEnricher:
    if name in ("null", "offline", "none"):
        return NullWeatherEnricher()
    if name in ("open_meteo", "open_meteo_archive"):
        return OpenMeteoWeatherEnricher()
    raise ValueError(f"unknown weather enricher {name!r}")
