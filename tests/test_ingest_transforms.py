"""Transforms are tested on frames shaped like gridstatus / Open-Meteo output; no network."""

from dataclasses import replace

import pandas as pd

from pjm_desk.ingest.pjm import PJMIngestor
from pjm_desk.ingest.weather import WeatherIngestor
from tests.conftest import et


def test_lmp_frame_stamps_da_publish_time_on_dst_day(store, settings):
    ing = PJMIngestor(store, settings)
    hours = pd.date_range(
        et("2026-03-08 00:00"), et("2026-03-09 00:00"), freq="h", inclusive="left"
    )
    raw = pd.DataFrame(
        {
            "Interval Start": hours,
            "Interval End": hours + pd.Timedelta(hours=1),
            "Market": "DAY_AHEAD_HOURLY",
            "Location Id": "51217",
            "Location Name": "WESTERN HUB",
            "Location Type": "HUB",
            "LMP": 30.0,
            "Energy": 28.0,
            "Congestion": 1.0,
            "Loss": 1.0,
        }
    )
    out = ing._lmp_frame(raw, ing._da_publish)
    assert len(out) == 23
    assert out["node_id"].iloc[0] == 51217
    assert (out["publish_time"].dt.tz_convert("America/New_York") == et("2026-03-07 13:30")).all()
    store.upsert("lmp_da_hourly", out)
    assert store.count_where("lmp_da_hourly", "1=1") == 23


def test_load_forecast_melt(store, settings):
    ing = PJMIngestor(store, settings)
    raw = pd.DataFrame(
        {
            "Publish Time": [et("2026-07-14 09:00")] * 2,
            "Interval Start": [et("2026-07-15 00:00"), et("2026-07-15 01:00")],
            "Interval End": [et("2026-07-15 01:00"), et("2026-07-15 02:00")],
            "RTO": [100000.0, 98000.0],
            "MIDATL": [50000.0, 49000.0],
            "PECO": [6000.0, 5900.0],
        }
    )
    out = ing._load_forecast_frame(raw)
    assert set(out["area"]) == {"RTO", "MIDATL", "PECO"}
    assert len(out) == 6
    store.upsert("load_forecast", out)


def test_weather_forecast_publish_time(store, settings, monkeypatch):
    one_station = replace(settings, stations=settings.stations[:1])
    w = WeatherIngestor(store, one_station)
    times = (
        pd.date_range("2026-07-15T00:00", periods=3, freq="h").strftime("%Y-%m-%dT%H:%M").tolist()
    )
    payload = {
        "hourly": {
            "time": times,
            "temperature_2m_previous_day1": [30.0, 30.5, 31.0],
            "temperature_2m_previous_day2": [28.0, 28.5, 29.0],
        }
    }
    monkeypatch.setattr(w, "_get", lambda url, params: payload)
    n = w.forecasts("2026-07-15", "2026-07-15")
    assert n == 6
    rows = store.query("SELECT * FROM weather_forecast ORDER BY lead_days, interval_start")
    first = rows.iloc[0]
    assert first["lead_days"] == 1
    assert pd.Timestamp(first["publish_time"]) == pd.Timestamp("2026-07-14T06:00", tz="UTC")
