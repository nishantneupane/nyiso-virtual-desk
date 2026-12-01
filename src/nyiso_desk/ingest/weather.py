"""Open-Meteo weather: ERA5-based actuals and archived forecasts ("previous runs").

The previous-runs API returns, for each hour, the forecast issued N days earlier
(variable_previous_dayN). That is the vintage a day-ahead trader actually had. We stamp each
row publish_time = interval_start - N days + latency_hours, and let the point-in-time query
pick the latest vintage that existed before the 10:30 ET close. No key is required.
"""

from __future__ import annotations

import time

import pandas as pd
import requests

from nyiso_desk.config import Settings
from nyiso_desk.ingest.common import archive_raw, month_chunks
from nyiso_desk.store import Store

ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
PREVIOUS_RUNS_URL = "https://previous-runs-api.open-meteo.com/v1/forecast"


class WeatherIngestor:
    def __init__(
        self,
        store: Store,
        settings: Settings,
        session: requests.Session | None = None,
        pause_s: float = 0.3,
    ) -> None:
        self.store = store
        self.settings = settings
        self.session = session or requests.Session()
        self.pause_s = pause_s

    def _get(self, url: str, params: dict, attempts: int = 4) -> dict:
        """GET with backoff: the archive endpoints occasionally drop long-running connections."""
        delay = 2.0
        for attempt in range(1, attempts + 1):
            try:
                r = self.session.get(url, params=params, timeout=120)
                if r.status_code == 429 or r.status_code >= 500:
                    raise requests.HTTPError(f"{r.status_code} from Open-Meteo", response=r)
                r.raise_for_status()
                time.sleep(self.pause_s)
                return r.json()
            except (requests.ConnectionError, requests.Timeout, requests.HTTPError) as exc:
                if attempt == attempts:
                    raise
                time.sleep(delay)
                delay *= 3
                self.session = requests.Session()
                last = exc  # noqa: F841 - kept for debugging
        raise RuntimeError("unreachable")

    def _complete(self, table: str, lo: pd.Timestamp, hi: pd.Timestamp) -> bool:
        latest = self.store.max_where(
            table, "interval_start", "interval_start >= ? AND interval_start < ?", [lo, hi]
        )
        if latest is None:
            return False
        latest = pd.Timestamp(latest)
        latest = latest.tz_localize("UTC") if latest.tzinfo is None else latest
        return latest >= hi - pd.Timedelta(days=1)

    def _chunks(self, start: str, end: str, table: str, force: bool):
        """Month chunks of [start, end] (inclusive dates, UTC) that are not already stored."""
        end_excl = (pd.Timestamp(end) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
        for cs, ce in month_chunks(start, end_excl):
            lo, hi = cs.tz_localize("UTC"), ce.tz_localize("UTC")
            if not force and self._complete(table, lo, hi):
                continue
            yield cs.strftime("%Y-%m-%d"), (ce - pd.Timedelta(days=1)).strftime("%Y-%m-%d")

    @staticmethod
    def _hourly_frame(payload: dict) -> pd.DataFrame:
        hourly = payload["hourly"]
        df = pd.DataFrame(hourly)
        df["interval_start"] = pd.to_datetime(df.pop("time"), utc=True)
        return df

    def actuals(self, start: str, end: str, force: bool = False) -> int:
        """Hourly actuals for [start, end] dates (inclusive), all stations. Resumes by month."""
        written = 0
        for cs, ce in self._chunks(start, end, "weather_actual", force):
            written += self._actuals_chunk(cs, ce)
        return written

    def _actuals_chunk(self, start: str, end: str) -> int:
        lag = pd.Timedelta(hours=1, days=self.settings.lags.weather_actual_days)
        written = 0
        for st in self.settings.stations:
            payload = self._get(
                ARCHIVE_URL,
                {
                    "latitude": st.lat,
                    "longitude": st.lon,
                    "start_date": start,
                    "end_date": end,
                    "hourly": ",".join(self.settings.weather_variables),
                    "timezone": "UTC",
                },
            )
            df = self._hourly_frame(payload)
            archive_raw(
                self.settings.raw_dir,
                "weather_actual",
                df.assign(station=st.key),
                f"{st.key}_{start}_{end}",
            )
            long = df.melt(id_vars=["interval_start"], var_name="variable", value_name="value")
            long["station"] = st.key
            long["publish_time"] = long["interval_start"] + lag
            long = long.dropna(subset=["value"])
            written += self.store.upsert(
                "weather_actual",
                long[["interval_start", "station", "variable", "value", "publish_time"]],
            )
        return written

    def forecasts(self, start: str, end: str, force: bool = False) -> int:
        """Archived forecasts for [start, end] dates (inclusive), all stations and lead days. Resumes by month."""
        written = 0
        for cs, ce in self._chunks(start, end, "weather_forecast", force):
            written += self._forecasts_chunk(cs, ce)
        return written

    def _forecasts_chunk(self, start: str, end: str) -> int:
        latency = pd.Timedelta(hours=self.settings.weather_latency_hours)
        written = 0
        for st in self.settings.stations:
            hourly_vars = [
                f"{v}_previous_day{d}"
                for v in self.settings.weather_variables
                for d in self.settings.weather_lead_days
            ]
            payload = self._get(
                PREVIOUS_RUNS_URL,
                {
                    "latitude": st.lat,
                    "longitude": st.lon,
                    "start_date": start,
                    "end_date": end,
                    "hourly": ",".join(hourly_vars),
                    "timezone": "UTC",
                },
            )
            df = self._hourly_frame(payload)
            archive_raw(
                self.settings.raw_dir,
                "weather_forecast",
                df.assign(station=st.key),
                f"{st.key}_{start}_{end}",
            )
            long = df.melt(id_vars=["interval_start"], var_name="raw", value_name="value").dropna(
                subset=["value"]
            )
            parts = long["raw"].str.extract(r"^(?P<variable>.+)_previous_day(?P<lead>\d+)$")
            long["variable"] = parts["variable"]
            long["lead_days"] = parts["lead"].astype(int)
            long["station"] = st.key
            long["publish_time"] = (
                long["interval_start"] - pd.to_timedelta(long["lead_days"], unit="D") + latency
            )
            written += self.store.upsert(
                "weather_forecast",
                long[
                    ["publish_time", "interval_start", "station", "variable", "lead_days", "value"]
                ],
            )
        return written
