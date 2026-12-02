"""A small store for the live desk: the last `window_days` of every feed the panel reads.

The backfilled store is 2.4 GB on one machine; the daily job runs on a runner that starts empty.
So it keeps its own DuckDB file with a rolling window of exactly the eight NYISO feeds and the
one weather feed that `model.features.build_panel` reads, pulled through the same ingestors with
the same publish-time stamps. The ingestors skip a month that is already complete in the file
(the Actions cache carries the file between runs) and re-pull the current month every day. One
failed feed is recorded, not fatal: the panel builder then sees missing features and the desk
decides whether to stand down.
"""

from __future__ import annotations

import dataclasses
import tempfile
from pathlib import Path

import pandas as pd

from nyiso_desk.config import TZ, Settings
from nyiso_desk.store import Store

FEEDS: tuple[tuple[str, str], ...] = (
    ("DA zonal prices", "lmp_da_hourly"),
    ("RT hourly zonal prices", "lmp_rt_hourly"),
    ("load forecast vintages", "load_forecast"),
    ("BTM solar forecast vintages", "renewable_forecast"),
    ("actual zonal load", "load_actual_hourly"),
    ("DA limiting constraints", "constraints_da_hourly"),
    ("fuel mix", "fuel_mix_5min"),
    ("scheduled virtuals by zone (P-59)", "virtual_zonal_hourly"),
    ("weather forecasts, lead 2", "weather_forecast"),
)
FEED_COLUMNS = ["feed", "table", "rows_written", "latest_et", "seconds", "status", "error"]


class LiveStore:
    def __init__(
        self, path: str | Path, settings: Settings, window_days: int = 45, verbose: bool = False
    ) -> None:
        self.path = Path(path)
        self.store = Store(self.path)
        self.settings = settings
        self.window_days = int(window_days)
        self.verbose = verbose

    def window(self, day) -> tuple[str, str]:
        """[start, end) as dates: `window_days` before the operating day through the day itself."""
        d = pd.Timestamp(day).normalize()
        start = d - pd.Timedelta(days=self.window_days)
        end = d + pd.Timedelta(days=1)
        return start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")

    def latest(self, table: str) -> pd.Timestamp | None:
        col = "publish_time" if table == "load_forecast" else "interval_start"
        v = self.store.scalar(f"SELECT max({col}) FROM {table}")
        if v is None:
            return None
        ts = pd.Timestamp(v)
        ts = ts.tz_localize("UTC") if ts.tzinfo is None else ts
        return ts.tz_convert(TZ)

    def pull(self, day, log=None) -> pd.DataFrame:
        """Pull every feed for the window ending on `day`; one row of status per feed."""
        from nyiso_desk.ingest.nyiso import NYISOIngestor
        from nyiso_desk.ingest.nyiso_reports import ReportsIngestor
        from nyiso_desk.ingest.weather import WeatherIngestor

        log = log or (lambda *_: None)
        start, end = self.window(day)
        rows = []
        with tempfile.TemporaryDirectory() as tmp:
            settings = dataclasses.replace(self.settings, raw_dir=Path(tmp))
            ing = NYISOIngestor(self.store, settings, verbose=self.verbose)
            rep = ReportsIngestor(self.store, settings, verbose=self.verbose)
            wx = WeatherIngestor(self.store, settings)
            calls = {
                "lmp_da_hourly": lambda: ing.lmp_da_hourly(start, end),
                "lmp_rt_hourly": lambda: ing.lmp_rt_hourly(start, end),
                "load_forecast": lambda: ing.load_forecast(start, end),
                "renewable_forecast": lambda: ing.btm_solar_forecast(start, end),
                "load_actual_hourly": lambda: ing.load_actual_hourly(start, end),
                "constraints_da_hourly": lambda: ing.constraints_da_hourly(start, end),
                "fuel_mix_5min": lambda: ing.fuel_mix(start, end),
                "virtual_zonal_hourly": lambda: rep.zonal_bid_load(start, end),
                # inclusive end: the extra UTC day covers the last Eastern hours of the day
                "weather_forecast": lambda: wx.forecasts(start, end),
            }
            for name, table in FEEDS:
                t0 = pd.Timestamp.now()
                try:
                    written = int(calls[table]())
                    status, error = "ok", ""
                except Exception as exc:  # noqa: BLE001 - one feed must not stop the desk
                    written, status, error = 0, "failed", f"{type(exc).__name__}: {exc}"[:200]
                latest = self.latest(table)
                row = {
                    "feed": name,
                    "table": table,
                    "rows_written": written,
                    "latest_et": latest.strftime("%Y-%m-%d %H:%M") if latest is not None else "",
                    "seconds": round((pd.Timestamp.now() - t0).total_seconds(), 1),
                    "status": status,
                    "error": error,
                }
                rows.append(row)
                log(
                    f"  {name}: {status}, {written:,} rows written, latest {row['latest_et'] or 'none'}"
                    + (f" ({error})" if error else "")
                )
        return pd.DataFrame(rows, columns=FEED_COLUMNS)
