"""NYISO public-data ingestion via gridstatus. No account, no key.

Each method pulls one feed for a date range, archives the raw frame, maps it onto the desk
schema with a conservative publish_time, and upserts. Pulls are chunked by month and, by
default, months that already have rows are skipped so a long backfill can be resumed.
"""

from __future__ import annotations

import pandas as pd

from nyiso_desk import clock
from nyiso_desk.config import TZ, Settings
from nyiso_desk.ingest.common import archive_raw, month_chunks, normalize, pick, to_utc
from nyiso_desk.store import Store

ZONE_ID_COLUMNS = {"interval_start", "interval_end", "publish_time", "time", "forecast_time"}


class NYISOIngestor:
    def __init__(self, store: Store, settings: Settings, verbose: bool = False) -> None:
        self.store = store
        self.settings = settings
        self.verbose = verbose
        self._client = None
        self._ids = settings.node_id_by_name()

    @property
    def client(self):
        if self._client is None:
            from gridstatus import NYISO

            self._client = NYISO()
        return self._client

    # -- helpers --------------------------------------------------------------------------
    def _log(self, msg: str) -> None:
        if self.verbose:
            print(msg)

    def _chunked(
        self,
        table,
        start,
        end,
        fetch,
        transform,
        force=False,
        time_col="interval_start",
        label=None,
    ) -> int:
        written = 0
        for cs, ce in month_chunks(start, end):
            lo, hi = cs.tz_localize(TZ).tz_convert("UTC"), ce.tz_localize(TZ).tz_convert("UTC")
            if not force and self._chunk_complete(table, time_col, lo, hi):
                self._log(f"{table}: {cs.date()}..{ce.date()} present, skipping")
                continue
            self._log(f"{table}: pulling {cs.date()}..{ce.date()}")
            try:
                raw = fetch(cs, ce)
            except Exception as exc:  # noqa: BLE001 - one bad month must not kill a backfill
                self._log(f"{table}: {cs.date()}..{ce.date()} failed: {exc}")
                continue
            if raw is None or raw.empty:
                self._log(f"{table}: no rows for {cs.date()}..{ce.date()}")
                continue
            archive_raw(self.settings.raw_dir, label or table, raw, f"{cs:%Y-%m}")
            written += self.store.upsert(table, transform(raw))
        return written

    def _chunk_complete(
        self, table: str, time_col: str, lo: pd.Timestamp, hi: pd.Timestamp
    ) -> bool:
        """A month is complete when its rows reach its last day and cover its days; the current month never is."""
        latest = self.store.max_where(
            table, time_col, f"{time_col} >= ? AND {time_col} < ?", [lo, hi]
        )
        if latest is None:
            return False
        latest = pd.Timestamp(latest)
        if latest.tzinfo is None:
            latest = latest.tz_localize("UTC")
        if latest < hi - pd.Timedelta(days=1):
            return False
        # A month whose last day is present can still have a hole in the middle (a failed daily
        # file): every feed here posts daily, so require (almost) every day to be present too.
        days = self.store.scalar(
            f"SELECT count(DISTINCT CAST({time_col} AS DATE)) FROM {table} "
            f"WHERE {time_col} >= ? AND {time_col} < ?",
            [lo, hi],
        )
        return int(days or 0) >= (hi - lo).days - 1

    def _da_publish(self, interval_start: pd.Series) -> pd.Series:
        hh, mm = self.settings.market.da_results
        return clock.shift_wall_series(interval_start, days=-1, hh=hh, mm=mm)

    def _zone_long(
        self, raw: pd.DataFrame, value_name: str, publish_col: str = "publish_time"
    ) -> pd.DataFrame:
        """Melt a NYISO wide-by-zone frame into (publish_time, interval_start, area, value).

        Zone names are kept exactly as NYISO spells them (upper-cased), so they match the
        Location names in the price files: 'N.Y.C.', 'HUD VL', 'MHK VL'.
        """
        rename = {
            "Interval Start": "interval_start",
            "Interval End": "interval_end",
            "Publish Time": publish_col,
            "Forecast Time": publish_col,
            "Time": "interval_start",
        }
        if "Interval Start" in raw.columns:
            rename.pop("Time")
        if "Publish Time" in raw.columns:
            rename.pop("Forecast Time")
        df = raw.rename(columns={k: v for k, v in rename.items() if k in raw.columns})
        if "interval_start" not in df.columns:
            raise KeyError(f"no time column in {list(raw.columns)}")
        id_cols = [c for c in ("interval_start", publish_col) if c in df.columns]
        value_cols = [c for c in df.columns if c not in ZONE_ID_COLUMNS and c not in id_cols]
        long = df.melt(
            id_vars=id_cols, value_vars=value_cols, var_name="area", value_name=value_name
        )
        long["area"] = long["area"].astype(str).str.strip().str.upper()
        long[value_name] = pd.to_numeric(long[value_name], errors="coerce")
        long["interval_start"] = to_utc(long["interval_start"])
        if publish_col in long.columns:
            long[publish_col] = to_utc(long[publish_col])
        return long.dropna(subset=[value_name])

    # -- prices ---------------------------------------------------------------------------
    def _lmp_frame(self, raw: pd.DataFrame, publish) -> pd.DataFrame:
        df = normalize(raw)
        names = df[pick(df, "location")].astype(str).str.upper()
        out = pd.DataFrame(
            {
                "interval_start": to_utc(df["interval_start"]),
                "node_id": names.map(self._ids).astype("Int64"),
                "node_name": names,
                "node_type": "ZONE",
                "lmp": pd.to_numeric(df["lmp"], errors="coerce"),
                "energy": pd.to_numeric(df["energy"], errors="coerce"),
                "congestion": pd.to_numeric(df["congestion"], errors="coerce"),
                "loss": pd.to_numeric(df["loss"], errors="coerce"),
            }
        ).dropna(subset=["node_id"])
        out["publish_time"] = publish(out["interval_start"])
        return out

    def lmp_da_hourly(self, start, end, force: bool = False) -> int:
        from gridstatus import Markets

        return self._chunked(
            "lmp_da_hourly",
            start,
            end,
            fetch=lambda s, e: self.client.get_lmp(
                date=s,
                end=e,
                market=Markets.DAY_AHEAD_HOURLY,
                location_type="zone",
                verbose=self.verbose,
            ),
            transform=lambda raw: self._lmp_frame(raw, self._da_publish),
            force=force,
        )

    def lmp_rt_5min(self, start, end, force: bool = False) -> int:
        from gridstatus import Markets

        lag = pd.Timedelta(minutes=5 + self.settings.lags.rt_5min_minutes)
        return self._chunked(
            "lmp_rt_5min",
            start,
            end,
            fetch=lambda s, e: self.client.get_lmp(
                date=s,
                end=e,
                market=Markets.REAL_TIME_5_MIN,
                location_type="zone",
                verbose=self.verbose,
            ),
            transform=lambda raw: self._lmp_frame(raw, lambda iv: iv + lag),
            force=force,
        )

    def lmp_rt_hourly(self, start, end, force: bool = False) -> int:
        from gridstatus import Markets

        lag = pd.Timedelta(minutes=60 + self.settings.lags.rt_hourly_minutes)
        return self._chunked(
            "lmp_rt_hourly",
            start,
            end,
            fetch=lambda s, e: self.client.get_lmp(
                date=s,
                end=e,
                market=Markets.REAL_TIME_HOURLY,
                location_type="zone",
                verbose=self.verbose,
            ),
            transform=lambda raw: self._lmp_frame(raw, lambda iv: iv + lag),
            force=force,
        )

    # -- load -----------------------------------------------------------------------------
    def load_forecast(self, start, end, force: bool = False) -> int:
        """NYISO's daily zonal load forecast files, one vintage per publish day (system + 11 zones)."""

        def transform(raw: pd.DataFrame) -> pd.DataFrame:
            long = self._zone_long(raw, "load_mw")
            return long[["publish_time", "interval_start", "area", "load_mw"]]

        return self._chunked(
            "load_forecast",
            start,
            end,
            fetch=lambda s, e: self.client.get_zonal_load_forecast(
                date=s, end=e, verbose=self.verbose
            ),
            transform=transform,
            force=force,
            time_col="publish_time",
        )

    def load_actual_hourly(self, start, end, force: bool = False) -> int:
        lag = pd.Timedelta(minutes=60 + self.settings.lags.load_actual_minutes)

        def transform(raw: pd.DataFrame) -> pd.DataFrame:
            long = self._zone_long(raw.rename(columns={"Load": "NYISO"}), "load_mw")
            long["interval_start"] = long["interval_start"].dt.floor("h")
            out = long.groupby(["interval_start", "area"], as_index=False)["load_mw"].mean()
            out["is_verified"] = False
            out["publish_time"] = out["interval_start"] + lag
            return out

        return self._chunked(
            "load_actual_hourly",
            start,
            end,
            fetch=lambda s, e: self.client.get_load(date=s, end=e, verbose=self.verbose),
            transform=transform,
            force=force,
        )

    # -- behind-the-meter solar forecast ------------------------------------------------------
    def btm_solar_forecast(self, start, end, force: bool = False) -> int:
        def transform(raw: pd.DataFrame) -> pd.DataFrame:
            long = self._zone_long(raw, "forecast_mw")
            long["kind"] = "btm_solar_" + long["area"]
            return long[["publish_time", "interval_start", "kind", "forecast_mw"]]

        return self._chunked(
            "renewable_forecast",
            start,
            end,
            fetch=lambda s, e: self.client.get_btm_solar_forecast(
                date=s, end=e, verbose=self.verbose
            ),
            transform=transform,
            force=force,
            time_col="publish_time",
            label="btm_solar_forecast",
        )

    # -- outages ---------------------------------------------------------------------------
    def gen_outages(self, start=None, end=None, force: bool = False) -> int:
        """NYISO serves only its latest generation-outage forecast, so every run archives today's
        vintage. History accumulates from the day you start running the desk."""
        raw = self.client.get_generation_outages_forecast(date="latest", verbose=self.verbose)
        if raw is None or raw.empty:
            return 0
        archive_raw(
            self.settings.raw_dir, "gen_outages", raw, pd.Timestamp.utcnow().strftime("%Y-%m-%d")
        )
        df = normalize(raw)
        out = pd.DataFrame(
            {
                "publish_time": to_utc(df["publish_time"]),
                "interval_start": to_utc(df["interval_start"]),
                "region": "NYISO",
                "planned_mw": float("nan"),
                "maintenance_mw": float("nan"),
                "forced_mw": float("nan"),
                "total_mw": pd.to_numeric(df["generation_outage"], errors="coerce"),
            }
        )
        return self.store.upsert("gen_outages", out)

    # -- congestion ------------------------------------------------------------------------
    def _constraint_frame(self, raw: pd.DataFrame, publish) -> pd.DataFrame:
        df = normalize(raw)
        out = pd.DataFrame(
            {
                "interval_start": to_utc(df["interval_start"]),
                "monitored_facility": df["limiting_facility"].astype(str),
                "contingency_facility": df["contingency"].fillna("").astype(str),
                "shadow_price": pd.to_numeric(df["constraint_cost"], errors="coerce"),
            }
        )
        out["publish_time"] = publish(out["interval_start"])
        return out

    def constraints_da_hourly(self, start, end, force: bool = False) -> int:
        return self._chunked(
            "constraints_da_hourly",
            start,
            end,
            fetch=lambda s, e: self.client.get_limiting_constraints_day_ahead(
                date=s, end=e, verbose=self.verbose
            ),
            transform=lambda raw: self._constraint_frame(raw, self._da_publish),
            force=force,
        )

    def constraints_rt_5min(self, start, end, force: bool = False) -> int:
        lag = pd.Timedelta(minutes=5 + self.settings.lags.rt_5min_minutes)
        return self._chunked(
            "constraints_rt_5min",
            start,
            end,
            fetch=lambda s, e: self.client.get_limiting_constraints_real_time(
                date=s, end=e, verbose=self.verbose
            ),
            transform=lambda raw: self._constraint_frame(raw, lambda iv: iv + lag),
            force=force,
        )

    def interface_flows(self, start, end, force: bool = False) -> int:
        lag = pd.Timedelta(minutes=5 + self.settings.lags.rt_5min_minutes)

        def transform(raw: pd.DataFrame) -> pd.DataFrame:
            df = normalize(raw)
            out = pd.DataFrame(
                {
                    "interval_start": to_utc(df["interval_start"]),
                    "interface": df["interface_name"].astype(str),
                    "point_id": pd.to_numeric(df["point_id"], errors="coerce").astype("Int64"),
                    "flow_mw": pd.to_numeric(df["flow_mw"], errors="coerce"),
                    "pos_limit_mw": pd.to_numeric(df["positive_limit_mw"], errors="coerce"),
                    "neg_limit_mw": pd.to_numeric(df["negative_limit_mw"], errors="coerce"),
                }
            ).dropna(subset=["point_id"])
            out["publish_time"] = out["interval_start"] + lag
            return out

        return self._chunked(
            "interface_flows_5min",
            start,
            end,
            fetch=lambda s, e: self.client.get_interface_limits_and_flows_5_min(
                date=s, end=e, verbose=self.verbose
            ),
            transform=transform,
            force=force,
        )

    # -- ancillary services ----------------------------------------------------------------------
    def as_prices_da_hourly(self, start, end, force: bool = False) -> int:
        def transform(raw: pd.DataFrame) -> pd.DataFrame:
            df = normalize(raw)
            products = [
                c for c in df.columns if c not in ("interval_start", "interval_end", "zone", "time")
            ]
            long = df.melt(
                id_vars=["interval_start", "zone"],
                value_vars=products,
                var_name="product",
                value_name="price",
            )
            out = pd.DataFrame(
                {
                    "interval_start": to_utc(long["interval_start"]),
                    "zone": long["zone"].astype(str).str.upper(),
                    "product": long["product"].astype(str),
                    "price": pd.to_numeric(long["price"], errors="coerce"),
                }
            )
            out["publish_time"] = self._da_publish(out["interval_start"])
            return out

        return self._chunked(
            "as_prices_da_hourly",
            start,
            end,
            fetch=lambda s, e: self.client.get_as_prices_day_ahead_hourly(
                date=s, end=e, verbose=self.verbose
            ),
            transform=transform,
            force=force,
        )

    # -- fuel mix ------------------------------------------------------------------------------
    def fuel_mix(self, start, end, force: bool = False) -> int:
        lag = pd.Timedelta(minutes=5 + self.settings.lags.load_actual_minutes)

        def transform(raw: pd.DataFrame) -> pd.DataFrame:
            long = self._zone_long(raw, "mw")
            out = long.rename(columns={"area": "fuel"})[["interval_start", "fuel", "mw"]]
            out["publish_time"] = out["interval_start"] + lag
            return out

        return self._chunked(
            "fuel_mix_5min",
            start,
            end,
            fetch=lambda s, e: self.client.get_fuel_mix(date=s, end=e, verbose=self.verbose),
            transform=transform,
            force=force,
        )
