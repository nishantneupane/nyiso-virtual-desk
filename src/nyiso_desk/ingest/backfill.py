"""The Week 2 backfill as a function: every feed the panel and the notes read, for one window.

`desk backfill` and `desk reproduce` share this list. Each step is isolated: a failure is
reported through `log` and the remaining steps still run, so a flaky feed never leaves the
store half-built in a way the next run cannot repair (every table upserts on its keys).
"""

from __future__ import annotations

from collections.abc import Callable

import pandas as pd

from nyiso_desk.config import Settings
from nyiso_desk.store import Store

Step = tuple[str, Callable[[], int]]


def pad_utc(end: str) -> str:
    """Open-Meteo dates are UTC; pad one day so the last Eastern hours of `end` are covered."""
    return (pd.Timestamp(end) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")


def steps(
    store: Store, settings: Settings, start: str, end: str, rt5: bool = False, verbose: bool = True
) -> list[Step]:
    """The feeds in the order they are pulled. The ingestors import lazily to keep `desk` quick."""
    from nyiso_desk.ingest.gas import GasIngestor
    from nyiso_desk.ingest.nyiso import NYISOIngestor
    from nyiso_desk.ingest.nyiso_reports import ReportsIngestor
    from nyiso_desk.ingest.weather import WeatherIngestor

    ing = NYISOIngestor(store, settings, verbose=verbose)
    reports = ReportsIngestor(store, settings, verbose)
    weather = WeatherIngestor(store, settings)
    actual_end = (pd.Timestamp(end) - pd.Timedelta(days=6)).strftime("%Y-%m-%d")
    out: list[Step] = [
        ("DA zonal prices", lambda: ing.lmp_da_hourly(start, end)),
        ("RT hourly zonal prices", lambda: ing.lmp_rt_hourly(start, end)),
        ("load forecast vintages", lambda: ing.load_forecast(start, end)),
        ("BTM solar forecast vintages", lambda: ing.btm_solar_forecast(start, end)),
        ("actual zonal load", lambda: ing.load_actual_hourly(start, end)),
        ("DA limiting constraints", lambda: ing.constraints_da_hourly(start, end)),
        ("DA ancillary prices", lambda: ing.as_prices_da_hourly(start, end)),
        ("scheduled virtuals by zone (P-59)", lambda: reports.zonal_bid_load(start, end)),
        ("DAM offered/scheduled totals (P-30)", lambda: reports.dam_energy(start, end)),
        ("generation outage forecast (latest vintage)", lambda: ing.gen_outages()),
        ("fuel mix", lambda: ing.fuel_mix(start, end)),
        ("weather actuals", lambda: weather.actuals(start, actual_end)),
        ("weather forecasts", lambda: weather.forecasts(start, pad_utc(end))),
    ]
    if rt5:
        out.insert(2, ("RT 5-minute zonal prices", lambda: ing.lmp_rt_5min(start, end)))
        out.insert(3, ("interface flows 5-minute", lambda: ing.interface_flows(start, end)))
        out.insert(4, ("RT limiting constraints", lambda: ing.constraints_rt_5min(start, end)))
    if settings.eia_api_key:
        gas = GasIngestor(store, settings)
        out.append(("Henry Hub", lambda: gas.henry_hub_daily(start, end)))
    return out


def run(
    store: Store,
    settings: Settings,
    start: str,
    end: str,
    rt5: bool = False,
    verbose: bool = True,
    log: Callable[[str], None] = print,
) -> dict[str, int | str]:
    """Pull every step for [start, end]. Returns rows written per step, or the error text."""
    results: dict[str, int | str] = {}
    for name, fn in steps(store, settings, start, end, rt5=rt5, verbose=verbose):
        try:
            rows = fn()
            results[name] = rows
            log(f"{name}: {rows} rows")
        except Exception as exc:  # noqa: BLE001 - report and continue
            results[name] = f"failed: {exc}"
            log(f"{name} failed: {exc}")
    return results
