"""`desk` command line: ingest, inspect, audit."""

from __future__ import annotations

from datetime import date, timedelta

import pandas as pd
import typer
from rich import print as rprint
from rich.table import Table

from pjm_desk import clock
from pjm_desk.config import load_settings
from pjm_desk.pit import LeakageError, build_information_set
from pjm_desk.store import Store

app = typer.Typer(
    help="PJM virtual desk: data layer and point-in-time tooling.", no_args_is_help=True
)
ingest = typer.Typer(help="Pull data into the store.", no_args_is_help=True)
app.add_typer(ingest, name="ingest")


def _store() -> tuple[Store, object]:
    s = load_settings()
    return Store(s.db_path), s


def _pjm(store, settings, verbose: bool):
    from pjm_desk.ingest.pjm import PJMIngestor

    return PJMIngestor(store, settings, verbose=verbose)


def _print_df(df: pd.DataFrame, title: str, max_rows: int = 40) -> None:
    t = Table(title=title)
    for c in df.columns:
        t.add_column(str(c))
    for _, row in df.head(max_rows).iterrows():
        t.add_row(*[str(v) for v in row.tolist()])
    rprint(t)


@app.command()
def init_db() -> None:
    """Create the DuckDB file and schema."""
    store, s = _store()
    rprint(f"[green]schema ready[/green] at {s.db_path} ({len(store.tables())} tables)")


@app.command()
def coverage() -> None:
    """Row counts and time span per table."""
    store, _ = _store()
    _print_df(store.coverage(), "store coverage")


@app.command()
def nodes(
    verify: bool = typer.Option(
        False, help="Resolve ids against PJM's pnode directory (needs API key)"
    ),
) -> None:
    """List configured nodes; with --verify, check them against PJM."""
    store, s = _store()
    if verify:
        _print_df(_pjm(store, s, False).verify_nodes(), "node verification")
    else:
        _print_df(
            pd.DataFrame([{"group": n.group, "id": n.id, "name": n.name} for n in s.nodes]),
            "configured nodes",
        )


@ingest.command("lmp")
def ingest_lmp(
    market: str = typer.Option("da", help="da | rt5 | rth"),
    start: str = typer.Option(...),
    end: str = typer.Option(...),
    groups: str = typer.Option("", help="comma list of node groups, default all"),
    force: bool = False,
    verbose: bool = True,
) -> None:
    store, s = _store()
    ids = s.node_ids([g for g in groups.split(",") if g]) if groups else None
    ing = _pjm(store, s, verbose)
    fn = {"da": ing.lmp_da_hourly, "rt5": ing.lmp_rt_5min, "rth": ing.lmp_rt_hourly}[market]
    rprint(f"rows written: {fn(start, end, node_ids=ids, force=force)}")


@ingest.command("load-forecast")
def ingest_load_forecast(
    start: str = typer.Option(None),
    end: str = typer.Option(None),
    current: bool = False,
    force: bool = False,
    verbose: bool = True,
) -> None:
    store, s = _store()
    ing = _pjm(store, s, verbose)
    if current:
        rprint(f"rows written: {ing.load_forecast_current()}")
    else:
        rprint(f"rows written: {ing.load_forecast_historical(start, end, force=force)}")


@ingest.command("load-actual")
def ingest_load_actual(
    start: str = typer.Option(...),
    end: str = typer.Option(...),
    force: bool = False,
    verbose: bool = True,
) -> None:
    store, s = _store()
    rprint(f"rows written: {_pjm(store, s, verbose).load_metered_hourly(start, end, force=force)}")


@ingest.command("renewables")
def ingest_renewables(verbose: bool = True) -> None:
    """Wind and solar forecast vintages. PJM serves ~30 days; run daily."""
    store, s = _store()
    rprint(f"rows written: {_pjm(store, s, verbose).renewable_forecasts()}")


@ingest.command("outages")
def ingest_outages(
    start: str = typer.Option(...),
    end: str = typer.Option(...),
    force: bool = False,
    verbose: bool = True,
) -> None:
    store, s = _store()
    rprint(f"rows written: {_pjm(store, s, verbose).gen_outages(start, end, force=force)}")


@ingest.command("constraints")
def ingest_constraints(
    market: str = typer.Option("da", help="da | rt"),
    start: str = typer.Option(...),
    end: str = typer.Option(...),
    force: bool = False,
    verbose: bool = True,
) -> None:
    store, s = _store()
    ing = _pjm(store, s, verbose)
    fn = {"da": ing.constraints_da_hourly, "rt": ing.constraints_rt_5min}[market]
    rprint(f"rows written: {fn(start, end, force=force)}")


@ingest.command("virtuals")
def ingest_virtuals(
    start: str = typer.Option(...),
    end: str = typer.Option(...),
    force: bool = False,
    verbose: bool = True,
) -> None:
    """Daily cleared INC/DEC/UTC MW (weekly file)."""
    store, s = _store()
    rprint(
        f"rows written: {_pjm(store, s, verbose).virtuals_cleared_daily(start, end, force=force)}"
    )


@ingest.command("inc-dec")
def ingest_inc_dec(
    start: str = typer.Option(...),
    end: str = typer.Option(...),
    force: bool = False,
    verbose: bool = True,
) -> None:
    """Hourly INC offers and DEC bids (four-month lag)."""
    store, s = _store()
    rprint(f"rows written: {_pjm(store, s, verbose).inc_dec_bids_hourly(start, end, force=force)}")


@ingest.command("demand-bids")
def ingest_demand_bids(
    start: str = typer.Option(...),
    end: str = typer.Option(...),
    force: bool = False,
    verbose: bool = True,
) -> None:
    """Hourly DA demand bids by area (six-month lag)."""
    store, s = _store()
    rprint(f"rows written: {_pjm(store, s, verbose).demand_bids_hourly(start, end, force=force)}")


@ingest.command("weather")
def ingest_weather(
    start: str = typer.Option(...),
    end: str = typer.Option(...),
    actuals: bool = True,
    forecasts: bool = True,
) -> None:
    """Open-Meteo actuals and archived forecasts for all stations (dates inclusive).

    Open-Meteo dates are UTC, so the request is padded one day so the last Eastern hours of
    `end` are covered.
    """
    from pjm_desk.ingest.weather import WeatherIngestor

    store, s = _store()
    w = WeatherIngestor(store, s)
    end_utc = (pd.Timestamp(end) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    if actuals:
        rprint(f"actual rows: {w.actuals(start, end_utc)}")
    if forecasts:
        rprint(f"forecast rows: {w.forecasts(start, end_utc)}")


@ingest.command("gas")
def ingest_gas(start: str = typer.Option(...), end: str = typer.Option(...)) -> None:
    from pjm_desk.ingest.gas import GasIngestor

    store, s = _store()
    rprint(f"rows written: {GasIngestor(store, s).henry_hub_daily(start, end)}")


@app.command()
def backfill(
    start: str = typer.Option("2021-01-01"),
    end: str = typer.Option(None),
    rt5: bool = typer.Option(False, help="also pull 5-minute RT LMPs (large)"),
    verbose: bool = True,
) -> None:
    """The Week-2 backfill in one command. Each step is isolated; failures are reported, not fatal."""
    from pjm_desk.ingest.gas import GasIngestor
    from pjm_desk.ingest.weather import WeatherIngestor

    store, s = _store()
    end = end or str(date.today())
    ing = _pjm(store, s, verbose)
    steps = [
        ("DA LMPs", lambda: ing.lmp_da_hourly(start, end)),
        ("RT hourly LMPs", lambda: ing.lmp_rt_hourly(start, end)),
        ("load forecast vintages", lambda: ing.load_forecast_historical(start, end)),
        ("metered load", lambda: ing.load_metered_hourly(start, end)),
        ("generation outages", lambda: ing.gen_outages(start, end)),
        ("DA constraints", lambda: ing.constraints_da_hourly(start, end)),
        ("cleared virtuals", lambda: ing.virtuals_cleared_daily(start, end)),
        ("renewable forecasts (last 30 days)", lambda: ing.renewable_forecasts()),
        (
            "weather actuals",
            lambda: WeatherIngestor(store, s).actuals(
                start, (pd.Timestamp(end) - pd.Timedelta(days=6)).strftime("%Y-%m-%d")
            ),
        ),
        (
            "weather forecasts",
            lambda: WeatherIngestor(store, s).forecasts(
                start, (pd.Timestamp(end) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
            ),
        ),
        ("Henry Hub", lambda: GasIngestor(store, s).henry_hub_daily(start, end)),
    ]
    if rt5:
        steps.insert(2, ("RT 5-minute LMPs", lambda: ing.lmp_rt_5min(start, end)))
    for name, fn in steps:
        try:
            rprint(f"[bold]{name}[/bold]: {fn()} rows")
        except Exception as exc:  # noqa: BLE001 - report and continue
            rprint(f"[red]{name} failed:[/red] {exc}")
    _print_df(store.coverage(), "store coverage")


@app.command()
def pit(day: str = typer.Option(..., help="operating day, YYYY-MM-DD"), show: int = 8) -> None:
    """Build the pre-close information set for an operating day and audit it for leakage."""
    store, _ = _store()
    info = build_information_set(store, day)
    rprint(f"operating day {info.operating_day}, cutoff {info.cutoff}, hours {len(info.hours)}")
    rprint(f"feature rows: {len(info.features)}, outcome rows: {len(info.outcomes)}")
    try:
        info.audit()
        rprint("[green]leakage audit passed[/green]")
    except LeakageError as exc:
        rprint(f"[red]LEAKAGE:[/red] {exc}")
        raise typer.Exit(code=1)
    if not info.features.empty:
        summary = (
            info.features.groupby("feature")
            .agg(rows=("value", "size"), last_publish=("publish_time", "max"))
            .reset_index()
        )
        _print_df(summary, "features by publish time", max_rows=60)
        wide = info.wide()
        rprint(wide.iloc[:show, : min(8, wide.shape[1])])


@app.command()
def smoke() -> None:
    """Check keys and make one tiny call per source."""
    store, s = _store()
    rprint(
        f"PJM_API_KEY: {'set' if s.pjm_api_key else '[red]missing[/red]'}   EIA_API_KEY: {'set' if s.eia_api_key else '[yellow]missing (optional)[/yellow]'}"
    )
    from pjm_desk.ingest.weather import WeatherIngestor

    d = (date.today() - timedelta(days=10)).isoformat()
    n = WeatherIngestor(store, s).forecasts(d, d)
    rprint(f"Open-Meteo archived forecasts for {d}: [green]{n} rows[/green]")
    if s.pjm_api_key:
        ing = _pjm(store, s, True)
        hub = s.node_ids(["hubs"])[:1]
        n = ing.lmp_da_hourly(
            d, (date.today() - timedelta(days=9)).isoformat(), node_ids=hub, force=True
        )
        rprint(f"PJM DA LMP for Western Hub on {d}: [green]{n} rows[/green]")
    if s.eia_api_key:
        from pjm_desk.ingest.gas import GasIngestor

        n = GasIngestor(store, s).henry_hub_daily(
            (date.today() - timedelta(days=30)).isoformat(), date.today().isoformat()
        )
        rprint(f"EIA Henry Hub last 30 days: [green]{n} rows[/green]")
    cutoff = clock.da_close(date.today())
    rprint(f"next DA close you are modeling against: {cutoff}")


if __name__ == "__main__":
    app()
