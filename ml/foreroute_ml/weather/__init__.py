"""Open-Meteo archive enricher and the offline stub."""

from .open_meteo import (
    OpenMeteoWeatherEnricher,
    map_hourly_frame,
    precipitation_type_from_wmo,
    snap_grid,
)

__all__ = [
    "OpenMeteoWeatherEnricher",
    "map_hourly_frame",
    "precipitation_type_from_wmo",
    "snap_grid",
]
