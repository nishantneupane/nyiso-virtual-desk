"""PJM Data Miner 2 ingestion via gridstatus.

Each method pulls one feed for a date range, archives the raw frame, maps it onto the desk
schema with a conservative publish_time, and upserts. Pulls are chunked by month and, by
default, months that already have rows are skipped so a long backfill can be resumed.

A free PJM Tools account provides the Data Miner 2 API key (env PJM_API_KEY). Non-members are
rate-limited and the API is flaky; gridstatus retries, we chunk.
"""

from __future__ import annotations

import pandas as pd

from pjm_desk import clock
from pjm_desk.config import TZ, Settings
from pjm_desk.ingest.common import archive_raw, month_chunks, normalize, pick, to_utc
from pjm_desk.store import Store


class PJMIngestor:
    def __init__(self, store: Store, settings: Settings, verbose: bool = False) -> None:
        self.store = store
        self.settings = settings
        self.verbose = verbose
        self._client = None

    @property
    def client(self):
        if self._client is None:
            from gridstatus import PJM

            if not self.settings.pjm_api_key:
                raise RuntimeError(
                    "PJM_API_KEY is not set. Register at PJM Tools (Data Miner 2) and put the key in .env"
                )
            self._client = PJM(api_key=self.settings.pjm_api_key)
        return self._client

    # -- helpers --------------------------------------------------------------------------
    def _log(self, msg: str) -> None:
        if self.verbose:
            print(msg)

    def _chunked(
        self,
        table: str,
        start,
        end,
        fetch,
        transform,
        force: bool = False,
        label: str | None = None,
    ) -> int:
        written = 0
        for cs, ce in month_chunks(start, end):
            if (
                not force
                and self.store.count_where(
                    table,
                    "interval_start >= ? AND interval_start < ?",
                    [cs.tz_localize(TZ).tz_convert("UTC"), ce.tz_localize(TZ).tz_convert("UTC")],
                )
                > 0
            ):
                self._log(f"{table}: {cs.date()}..{ce.date()} present, skipping")
                continue
            self._log(f"{table}: pulling {cs.date()}..{ce.date()}")
            raw = fetch(cs, ce)
            if raw is None or raw.empty:
                self._log(f"{table}: no rows for {cs.date()}..{ce.date()}")
                continue
            archive_raw(self.settings.raw_dir, label or table, raw, f"{cs:%Y-%m}")
            written += self.store.upsert(table, transform(raw))
        return written

    def _lmp_frame(self, raw: pd.DataFrame, publish: pd.Series) -> pd.DataFrame:
        df = normalize(raw)
        iv = pick(df, "interval_start")
        out = pd.DataFrame(
            {
                "interval_start": to_utc(df[iv]),
                "node_id": pd.to_numeric(
                    df[pick(df, "location_id", "pnode_id")], errors="coerce"
                ).astype("Int64"),
                "node_name": df[
                    pick(df, "location_name", "pnode_name", required=False) or "location_id"
                ].astype(str),
                "node_type": df[
                    pick(df, "location_type", "type", required=False) or "location_id"
                ].astype(str),
                "lmp": pd.to_numeric(
                    df[pick(df, "lmp", "total_lmp_da", "total_lmp_rt")], errors="coerce"
                ),
                "energy": pd.to_numeric(
                    df[pick(df, "energy", "system_energy_price_da", "system_energy_price_rt")],
                    errors="coerce",
                ),
                "congestion": pd.to_numeric(
                    df[pick(df, "congestion", "congestion_price_da", "congestion_price_rt")],
                    errors="coerce",
                ),
                "loss": pd.to_numeric(
                    df[pick(df, "loss", "marginal_loss_price_da", "marginal_loss_price_rt")],
                    errors="coerce",
                ),
            }
        )
        out["publish_time"] = publish(out["interval_start"]) if callable(publish) else publish
        return out.dropna(subset=["node_id"])

    def _da_publish(self, interval_start: pd.Series) -> pd.Series:
        hh, mm = self.settings.lags.da_results_local_time
        return clock.shift_wall_series(interval_start, days=-1, hh=hh, mm=mm)

    # -- prices ---------------------------------------------------------------------------
    def lmp_da_hourly(
        self, start, end, node_ids: list[int] | None = None, force: bool = False
    ) -> int:
        ids = node_ids or self.settings.node_ids()
        from gridstatus import Markets

        return self._chunked(
            "lmp_da_hourly",
            start,
            end,
            fetch=lambda s, e: self.client.get_lmp(
                date=s,
                end=e,
                market=Markets.DAY_AHEAD_HOURLY,
                locations=[str(i) for i in ids],
                verbose=self.verbose,
            ),
            transform=lambda raw: self._lmp_frame(raw, self._da_publish),
            force=force,
        )

    def lmp_rt_5min(
        self, start, end, node_ids: list[int] | None = None, force: bool = False
    ) -> int:
        ids = node_ids or self.settings.node_ids()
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
                locations=[str(i) for i in ids],
                verbose=self.verbose,
            ),
            transform=lambda raw: self._lmp_frame(raw, lambda iv: iv + lag),
            force=force,
        )

    def lmp_rt_hourly(
        self, start, end, node_ids: list[int] | None = None, force: bool = False
    ) -> int:
        ids = node_ids or self.settings.node_ids()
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
                locations=[str(i) for i in ids],
                verbose=self.verbose,
            ),
            transform=lambda raw: self._lmp_frame(raw, lambda iv: iv + lag),
            force=force,
        )

    # -- load -----------------------------------------------------------------------------
    def _load_forecast_frame(self, raw: pd.DataFrame) -> pd.DataFrame:
        df = normalize(raw)
        id_cols = [c for c in ("publish_time", "interval_start", "interval_end") if c in df.columns]
        value_cols = [c for c in df.columns if c not in id_cols]
        long = df.melt(
            id_vars=id_cols, value_vars=value_cols, var_name="area", value_name="load_mw"
        )
        return pd.DataFrame(
            {
                "publish_time": to_utc(long["publish_time"]),
                "interval_start": to_utc(long["interval_start"]),
                "area": long["area"].astype(str).str.upper(),
                "load_mw": pd.to_numeric(long["load_mw"], errors="coerce"),
            }
        ).dropna(subset=["load_mw"])

    def load_forecast_historical(self, start, end, force: bool = False) -> int:
        """Archived 7-day load forecast vintages (load_frcstd_hist). Chunked by month of publish time."""
        written = 0
        for cs, ce in month_chunks(start, end):
            if (
                not force
                and self.store.count_where(
                    "load_forecast",
                    "publish_time >= ? AND publish_time < ?",
                    [cs.tz_localize(TZ).tz_convert("UTC"), ce.tz_localize(TZ).tz_convert("UTC")],
                )
                > 0
            ):
                self._log(f"load_forecast: vintages {cs.date()}..{ce.date()} present, skipping")
                continue
            self._log(f"load_forecast: pulling vintages {cs.date()}..{ce.date()}")
            raw = self.client.get_load_forecast_historical(date=cs, end=ce, verbose=self.verbose)
            if raw is None or raw.empty:
                continue
            archive_raw(self.settings.raw_dir, "load_forecast_hist", raw, f"{cs:%Y-%m}")
            written += self.store.upsert("load_forecast", self._load_forecast_frame(raw))
        return written

    def load_forecast_current(self) -> int:
        """Today's live 7-day forecast (the vintage the live desk uses)."""
        raw = self.client.get_load_forecast(date="today", verbose=self.verbose)
        archive_raw(
            self.settings.raw_dir,
            "load_forecast_7day",
            raw,
            pd.Timestamp.utcnow().strftime("%Y-%m-%d"),
        )
        return self.store.upsert("load_forecast", self._load_forecast_frame(raw))

    def load_metered_hourly(self, start, end, force: bool = False) -> int:
        lag = pd.Timedelta(hours=1, days=self.settings.lags.load_metered_days)

        def transform(raw: pd.DataFrame) -> pd.DataFrame:
            df = normalize(raw)
            area = df[pick(df, "load_area", "zone")].astype(str)
            out = pd.DataFrame(
                {
                    "interval_start": to_utc(df["interval_start"]),
                    "area": area.str.upper(),
                    "load_mw": pd.to_numeric(df[pick(df, "mw", "load")], errors="coerce"),
                    "is_verified": df[pick(df, "is_verified", required=False) or "mw"].astype(bool)
                    if "is_verified" in df.columns
                    else False,
                }
            )
            out["publish_time"] = out["interval_start"] + lag
            return out

        return self._chunked(
            "load_actual_hourly",
            start,
            end,
            fetch=lambda s, e: self.client.get_load_metered_hourly(
                date=s, end=e, verbose=self.verbose
            ),
            transform=transform,
            force=force,
        )

    # -- renewables (PJM keeps only ~30 days: run this daily) -----------------------------------
    def renewable_forecasts(self, days_back: int = 29) -> int:
        end = pd.Timestamp.now(tz=TZ).normalize() + pd.Timedelta(days=1)
        start = end - pd.Timedelta(days=days_back)
        written = 0
        for kind, getter in (
            ("wind", self.client.get_wind_forecast_hourly),
            ("solar", self.client.get_solar_forecast_hourly),
        ):
            raw = getter(
                date=start.tz_localize(None), end=end.tz_localize(None), verbose=self.verbose
            )
            if raw is None or raw.empty:
                continue
            archive_raw(
                self.settings.raw_dir, f"{kind}_forecast", raw, f"{start:%Y-%m-%d}_{end:%Y-%m-%d}"
            )
            df = normalize(raw)
            frames = []
            for col, label in (
                (f"{kind}_forecast", kind),
                (f"{kind}_forecast_mwh", kind),
                ("solar_forecast_btm_mwh", "solar_btm"),
                ("solar_forecast_btm", "solar_btm"),
            ):
                if col in df.columns:
                    frames.append(
                        pd.DataFrame(
                            {
                                "publish_time": to_utc(
                                    df[pick(df, "publish_time", "evaluated_at_utc")]
                                ),
                                "interval_start": to_utc(df["interval_start"]),
                                "kind": label,
                                "forecast_mw": pd.to_numeric(df[col], errors="coerce"),
                            }
                        )
                    )
            if frames:
                written += self.store.upsert(
                    "renewable_forecast", pd.concat(frames, ignore_index=True)
                )
        return written

    # -- outages ---------------------------------------------------------------------------
    def gen_outages(self, start, end, force: bool = False) -> int:
        def transform(raw: pd.DataFrame) -> pd.DataFrame:
            df = normalize(raw)
            return pd.DataFrame(
                {
                    "publish_time": to_utc(df["publish_time"]),
                    "interval_start": to_utc(df["interval_start"]),
                    "region": df["region"].astype(str).str.upper(),
                    "planned_mw": pd.to_numeric(df["planned_outages_mw"], errors="coerce"),
                    "maintenance_mw": pd.to_numeric(df["maintenance_outages_mw"], errors="coerce"),
                    "forced_mw": pd.to_numeric(df["forced_outages_mw"], errors="coerce"),
                    "total_mw": pd.to_numeric(df["total_outages_mw"], errors="coerce"),
                }
            )

        return self._chunked(
            "gen_outages",
            start,
            end,
            fetch=lambda s, e: self.client.get_gen_outages_by_type(
                date=s, end=e, verbose=self.verbose
            ),
            transform=transform,
            force=force,
        )

    # -- congestion ------------------------------------------------------------------------
    def _constraint_frame(self, raw: pd.DataFrame, publish) -> pd.DataFrame:
        df = normalize(raw)
        out = pd.DataFrame(
            {
                "interval_start": to_utc(df["interval_start"]),
                "monitored_facility": df["monitored_facility"].astype(str),
                "contingency_facility": df["contingency_facility"].fillna("").astype(str),
                "shadow_price": pd.to_numeric(df["shadow_price"], errors="coerce"),
            }
        )
        out["publish_time"] = publish(out["interval_start"])
        return out

    def constraints_da_hourly(self, start, end, force: bool = False) -> int:
        return self._chunked(
            "constraints_da_hourly",
            start,
            end,
            fetch=lambda s, e: self.client.get_marginal_value_day_ahead_hourly(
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
            fetch=lambda s, e: self.client.get_marginal_value_real_time_5_min(
                date=s, end=e, verbose=self.verbose
            ),
            transform=lambda raw: self._constraint_frame(raw, lambda iv: iv + lag),
            force=force,
        )

    # -- virtual activity (study data) -----------------------------------------------------------
    def virtuals_cleared_daily(self, start, end, force: bool = False) -> int:
        lag = pd.Timedelta(days=self.settings.lags.virtuals_cleared_days)

        def transform(raw: pd.DataFrame) -> pd.DataFrame:
            df = normalize(raw)
            out = pd.DataFrame(
                {
                    "interval_start": to_utc(df["interval_start"]),
                    "inc_mw": pd.to_numeric(df["inc_mw"], errors="coerce"),
                    "dec_mw": pd.to_numeric(df["dec_mw"], errors="coerce"),
                    "utc_mw": pd.to_numeric(df["utc_mw"], errors="coerce"),
                }
            )
            out["publish_time"] = out["interval_start"] + lag
            return out

        return self._chunked(
            "virtuals_cleared_daily",
            start,
            end,
            fetch=lambda s, e: self.client.get_cleared_virtuals_daily(
                date=s, end=e, verbose=self.verbose
            ),
            transform=transform,
            force=force,
        )

    def inc_dec_bids_hourly(self, start, end, force: bool = False) -> int:
        lag = pd.Timedelta(days=self.settings.lags.inc_dec_bids_days)

        def transform(raw: pd.DataFrame) -> pd.DataFrame:
            df = normalize(raw)
            out = pd.DataFrame(
                {
                    "interval_start": to_utc(df["interval_start"]),
                    "modified_time": to_utc(df[pick(df, "publish_time", "modified_datetime_utc")]),
                    "price_point": pd.to_numeric(df["price_point"], errors="coerce"),
                    "inc_mw": pd.to_numeric(df["inc_mw"], errors="coerce"),
                    "dec_mw": pd.to_numeric(df["dec_mw"], errors="coerce"),
                }
            )
            out["publish_time"] = out["interval_start"] + lag
            return out

        return self._chunked(
            "inc_dec_bids_hourly",
            start,
            end,
            fetch=lambda s, e: self.client.get_inc_and_dec_bids_day_ahead_hourly(
                date=s, end=e, verbose=self.verbose
            ),
            transform=transform,
            force=force,
        )

    def demand_bids_hourly(self, start, end, force: bool = False) -> int:
        lag = pd.Timedelta(days=self.settings.lags.demand_bids_days)

        def transform(raw: pd.DataFrame) -> pd.DataFrame:
            df = normalize(raw)
            out = pd.DataFrame(
                {
                    "interval_start": to_utc(df["interval_start"]),
                    "area": df["area"].astype(str).str.upper(),
                    "demand_bid_mw": pd.to_numeric(df["demand_bid"], errors="coerce"),
                }
            )
            out["publish_time"] = out["interval_start"] + lag
            return out

        return self._chunked(
            "demand_bids_hourly",
            start,
            end,
            fetch=lambda s, e: self.client.get_day_ahead_demand_bids(
                date=s, end=e, verbose=self.verbose
            ),
            transform=transform,
            force=force,
        )

    # -- reference ---------------------------------------------------------------------------
    def verify_nodes(self) -> pd.DataFrame:
        """Resolve configured node ids against PJM's pnode directory."""
        directory = normalize(self.client.get_pnode_ids(include_terminated=True))
        directory["pnode_id"] = pd.to_numeric(directory["pnode_id"], errors="coerce").astype(
            "Int64"
        )
        rows = []
        for n in self.settings.nodes:
            hit = directory[directory["pnode_id"] == n.id]
            rows.append(
                {
                    "group": n.group,
                    "id": n.id,
                    "configured_name": n.name,
                    "pjm_name": hit["pnode_name"].iloc[0] if not hit.empty else None,
                    "pjm_type": hit["pnode_type"].iloc[0]
                    if (not hit.empty and "pnode_type" in hit)
                    else None,
                    "ok": (not hit.empty)
                    and str(hit["pnode_name"].iloc[0]).strip().upper() == n.name.upper(),
                }
            )
        return pd.DataFrame(rows)
