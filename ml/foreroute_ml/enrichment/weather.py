"""Weather attachment. Live Open-Meteo or an offline stub that leaves fields missing."""
from __future__ import annotations

from pathlib import Path
from typing import Protocol

import pandas as pd

from ..schema import WEATHER_FEATURES
from ..weather.open_meteo import OpenMeteoWeatherEnricher

WEATHER_COLS = WEATHER_FEATURES


class WeatherEnricher(Protocol):
    name: str
    source: str

    def attach(self, df: pd.DataFrame) -> pd.DataFrame: ...


_WEATHER_ALIASES = {
    "null": "stub",
    "none": "stub",
    "offline": "stub",
    "stub": "stub",
    "open-meteo": "open-meteo",
    "open-meteo-archive": "open-meteo",
}


def normalize_weather_source(name: str) -> str:
    key = str(name).strip().lower().replace("_", "-")
    if key not in _WEATHER_ALIASES:
        raise ValueError(f"unknown weather enricher {name!r} (expected open-meteo|stub)")
    return _WEATHER_ALIASES[key]


class NullWeatherEnricher:
    """Offline stub. Leaves weather missing so builds do not invent values."""

    source = "stub (offline; weather left missing, no invented values)"

    def __init__(self, name: str = "stub"):
        self.name = name

    def attach(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        for col in WEATHER_COLS:
            if col not in out.columns:
                out[col] = pd.NA
        out["weather_source"] = self.name
        return out


def get_weather_enricher(
    name: str = "stub",
    *,
    cache_dir: str | Path | None = None,
    cache_only: bool = False,
    grid_deg: float = 0.1,
    session=None,
) -> WeatherEnricher:
    kind = normalize_weather_source(name)
    if kind == "stub":
        return NullWeatherEnricher(name="stub")
    return OpenMeteoWeatherEnricher(
        cache_dir=cache_dir,
        cache_only=cache_only,
        grid_deg=grid_deg,
        session=session,
    )
