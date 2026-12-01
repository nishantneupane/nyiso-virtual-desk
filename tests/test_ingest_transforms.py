"""Transforms are tested on frames shaped like gridstatus / Open-Meteo output; no network."""

from dataclasses import replace

import pandas as pd

from nyiso_desk.ingest.nyiso import NYISOIngestor
from nyiso_desk.ingest.weather import WeatherIngestor
from tests.conftest import et


def test_lmp_frame_maps_zones_and_stamps_da_publish_time_on_dst_day(store, settings):
    ing = NYISOIngestor(store, settings)
    hours = pd.date_range(
        et("2026-03-08 00:00"), et("2026-03-09 00:00"), freq="h", inclusive="left"
    )
    zone = pd.DataFrame(
        {
            "Interval Start": hours,
            "Interval End": hours + pd.Timedelta(hours=1),
            "Market": "DAY_AHEAD_HOURLY",
            "Location": "N.Y.C.",
            "Location Type": "Zone",
            "LMP": 30.0,
            "Energy": 28.0,
            "Congestion": 1.0,
            "Loss": 1.0,
        }
    )
    gen = zone.assign(**{"Location": "FOO_GT_1", "Location Type": "Generator"})
    out = ing._lmp_frame(pd.concat([zone, gen], ignore_index=True), ing._da_publish)
    assert len(out) == 23  # generator rows are dropped; DST day has 23 hours
    assert set(out["node_id"]) == {61761}
    assert (out["publish_time"].dt.tz_convert("America/New_York") == et("2026-03-07 11:00")).all()
    store.upsert("lmp_da_hourly", out)
    assert store.count_where("lmp_da_hourly", "1=1") == 23


def test_zonal_load_forecast_keeps_nyiso_zone_spelling(store, settings):
    ing = NYISOIngestor(store, settings)
    raw = pd.DataFrame(
        {
            "Interval Start": [et("2026-07-15 00:00"), et("2026-07-15 01:00")],
            "Interval End": [et("2026-07-15 01:00"), et("2026-07-15 02:00")],
            "Publish Time": [et("2026-07-14 07:00")] * 2,
            "NYISO": [14430.0, 13920.0],
            "Capitl": [1169.0, 1141.0],
            "N.Y.C.": [4617.0, 4407.0],
            "Hud Vl": [996.0, 964.0],
        }
    )
    long = ing._zone_long(raw, "load_mw")
    assert set(long["area"]) == {"NYISO", "CAPITL", "N.Y.C.", "HUD VL"}
    assert len(long) == 8
    store.upsert("load_forecast", long[["publish_time", "interval_start", "area", "load_mw"]])


def test_actual_load_is_aggregated_to_hours(store, settings):
    ing = NYISOIngestor(store, settings)
    times = pd.date_range(
        et("2026-07-15 00:00"), periods=24, freq="5min"
    )  # two hours of 5-minute data
    raw = pd.DataFrame(
        {"Time": times, "Load": [100.0] * 12 + [200.0] * 12, "N.Y.C.": [40.0] * 12 + [60.0] * 12}
    )
    long = ing._zone_long(raw.rename(columns={"Load": "NYISO"}), "load_mw")
    long["interval_start"] = long["interval_start"].dt.floor("h")
    out = long.groupby(["interval_start", "area"], as_index=False)["load_mw"].mean()
    assert len(out) == 4
    assert out[out["area"] == "NYISO"]["load_mw"].tolist() == [100.0, 200.0]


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
