"""Open-Meteo enricher: units, WMO codes, grid cache, missingness, mocked HTTP."""
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pandas as pd
import pytest

from foreroute_ml.enrichment.weather import get_weather_enricher, normalize_weather_source
from foreroute_ml.schema import PRECIP_TYPES, WEATHER_FEATURES
from foreroute_ml.weather.open_meteo import (
    month_chunks,
    precipitation_type_from_wmo,
    snap_grid,
)


class _Response:
    def __init__(self, status, payload, headers=None):
        self.status_code = status
        self._payload = payload
        self.headers = headers or {}
        self.text = ""

    def json(self):
        return self._payload


def _hours(start: date, end: date):
    cur = datetime(start.year, start.month, start.day, tzinfo=timezone.utc)
    stop = datetime(end.year, end.month, end.day, 23, tzinfo=timezone.utc)
    while cur <= stop:
        yield cur
        cur += timedelta(hours=1)


def _payload(params, **overrides):
    start = date.fromisoformat(params["start_date"])
    end = date.fromisoformat(params["end_date"])
    times = [t.strftime("%Y-%m-%dT%H:%M") for t in _hours(start, end)]
    n = len(times)
    hourly = {
        "time": times,
        "temperature_2m": [-3.0] * n,
        "dew_point_2m": [-6.0] * n,
        "relative_humidity_2m": [90.0] * n,
        "wind_speed_10m": [15.5] * n,
        "visibility": [4000.0] * n,
        "precipitation": [2.5] * n,
        "weather_code": [66] * n,
        "rain": [2.5] * n,
        "snowfall": [0.0] * n,
    }
    hourly.update(overrides)
    return {"hourly": hourly}


class _Session:
    def __init__(self, handler):
        self.handler = handler
        self.calls = 0

    def get(self, url, params=None, timeout=None, headers=None):
        self.calls += 1
        return self.handler(dict(params or {}, _url=url), self.calls)


def _samples():
    return pd.DataFrame(
        {
            "lat": [42.01, 42.09],
            "lon": [-71.06, -71.02],
            "utc_ts": pd.to_datetime(["2024-01-15 18:10:00+00:00", "2024-01-15 18:40:00+00:00"], utc=True),
        }
    )


@pytest.mark.parametrize(
    ("code", "rain", "snow", "expected"),
    [
        (0, 0, 0, "none"),
        (45, 0, 0, "none"),
        (48, 0, 0, "none"),
        (51, 0.2, 0, "rain"),
        (61, 1, 0, "rain"),
        (80, 0, 0, "rain"),
        (66, 1, 0, "freezingRain"),
        (67, 0, 0, "freezingRain"),
        (56, 0, 0, "sleet"),
        (57, 0, 0, "sleet"),
        (71, 0, 1, "snow"),
        (85, 0, 0, "snow"),
        (0, 0, 0.4, "snow"),
        (95, 2, 0, "rain"),
        (None, 0, 0, None),
        (None, 1.0, 0, "rain"),
    ],
)
def test_wmo_mapping(code, rain, snow, expected):
    assert precipitation_type_from_wmo(code, rain, snow) == expected


def test_contract_precip_types_exclude_fog():
    assert PRECIP_TYPES == ("none", "rain", "snow", "sleet", "freezingRain")
    assert "fog" not in PRECIP_TYPES
    assert precipitation_type_from_wmo(45, 0, 0) == "none"
    assert precipitation_type_from_wmo(48, 0, 0) == "none"


def test_units_and_visibility_default():
    from foreroute_ml.weather.open_meteo import map_hourly_frame

    raw = pd.DataFrame(
        {
            "time": ["2024-01-15T18:00"],
            "temperature_2m": [-3.0],
            "dew_point_2m": [None],
            "relative_humidity_2m": [88],
            "wind_speed_10m": [15.5],
            "visibility": [None],
            "precipitation": [2.5],
            "weather_code": [61],
            "rain": [2.5],
            "snowfall": [0],
        }
    )
    mapped = map_hourly_frame(raw)
    assert mapped.loc[0, "temperature"] == -3.0
    assert mapped.loc[0, "wind_speed"] == 15.5
    assert mapped.loc[0, "visibility"] == 10.0
    assert mapped.loc[0, "precipitation_intensity"] == 2.5
    assert mapped.loc[0, "precipitation_type"] == "rain"
    assert np.isnan(mapped.loc[0, "dew_point"])
    assert list(WEATHER_FEATURES) == [
        "temperature",
        "precipitation_type",
        "precipitation_intensity",
        "wind_speed",
        "visibility",
        "humidity",
        "dew_point",
    ]


def test_grid_cache_and_no_invented_misses(tmp_path):
    session = _Session(lambda params, call: _Response(200, _payload(params)))
    enricher = get_weather_enricher("open-meteo", cache_dir=tmp_path, session=session, grid_deg=0.1)
    first = enricher.attach(_samples())
    assert session.calls == 2  # archive + historical-forecast visibility
    assert set(np.round(snap_grid([42.01, 42.09], [-71.06, -71.02], 0.1)[0], 4)) == {42.05}
    assert first["precipitation_type"].tolist() == ["freezingRain", "freezingRain"]
    assert first["visibility"].tolist() == [4.0, 4.0]
    assert first["precipitation_intensity"].tolist() == [2.5, 2.5]
    calls = session.calls
    second = enricher.attach(_samples())
    assert session.calls == calls
    assert second["temperature"].tolist() == first["temperature"].tolist()

    missed = pd.DataFrame(
        {
            "lat": [42.01],
            "lon": [-71.06],
            "utc_ts": pd.to_datetime(["2024-06-01 12:00:00+00:00"], utc=True),
        }
    )
    offline = get_weather_enricher("open-meteo", cache_dir=tmp_path, cache_only=True, grid_deg=0.1)
    out = offline.attach(missed)
    assert offline.http_calls == 0
    assert np.isnan(out.loc[0, "temperature"])
    assert out.loc[0, "precipitation_type"] is None
    assert out.loc[0, "visibility"] != 10


def test_retry_then_success_and_hard_failure(tmp_path):
    sleeps = []

    def handler(params, call):
        if call < 3:
            return _Response(429, {}, headers={"Retry-After": "0"})
        return _Response(200, _payload(params))

    session = _Session(handler)
    enricher = get_weather_enricher("open-meteo", cache_dir=tmp_path / "a", session=session, grid_deg=0.1)
    enricher.sleeper = sleeps.append
    out = enricher.attach(_samples().iloc[:1])
    assert session.calls == 4
    assert sleeps == [0.0, 0.0]
    assert out.loc[0, "precipitation_type"] == "freezingRain"

    def fail(params, call):
        return _Response(400, {"error": "bad"})

    bad = _Session(fail)
    enricher = get_weather_enricher("open-meteo", cache_dir=tmp_path / "b", session=bad, grid_deg=0.1)
    enricher.sleeper = lambda _s: None
    missed = enricher.attach(_samples().iloc[:1])
    assert np.isnan(missed.loc[0, "temperature"])
    assert missed.loc[0, "precipitation_type"] is None
    assert enricher.fetch_errors


def test_month_chunks_and_source_aliases():
    chunks = month_chunks(date(2024, 1, 31), date(2024, 3, 2))
    assert chunks == [
        (date(2024, 1, 31), date(2024, 1, 31)),
        (date(2024, 2, 1), date(2024, 2, 29)),
        (date(2024, 3, 1), date(2024, 3, 2)),
    ]
    assert normalize_weather_source("open_meteo") == "open-meteo"
    assert normalize_weather_source("stub") == "stub"
    assert get_weather_enricher("null").name == "stub"
    with pytest.raises(ValueError):
        normalize_weather_source("tilequery")


def test_visibility_from_historical_forecast_capped(tmp_path):
    def handler(params, call):
        n = len(_payload(params)["hourly"]["time"])
        if "forecast" in params.get("_url", ""):
            return _Response(200, _payload(params, visibility=[700.0] + [46000.0] * (n - 1)))
        return _Response(200, _payload(params, visibility=[None] * n))

    session = _Session(handler)
    enricher = get_weather_enricher("open-meteo", cache_dir=tmp_path, session=session, grid_deg=0.1)
    out = enricher.attach(_samples())
    assert out["visibility"].max() <= 10.0
    assert enricher.visibility_hours["observed"] > 0
    assert set(np.round(out["visibility"], 3)) <= {0.7, 10.0}


def test_daily_quota_stops_fetching(tmp_path):
    def handler(params, call):
        return _Response(429, {"error": True, "reason": "Daily API request limit exceeded. Please try again tomorrow."})

    session = _Session(handler)
    enricher = get_weather_enricher("open-meteo", cache_dir=tmp_path, session=session, grid_deg=0.1)
    enricher.sleeper = lambda _s: None
    out = enricher.attach(_samples())
    assert session.calls == 1
    assert enricher.quota_exhausted["status"] == 429
    assert out["temperature"].isna().all()
