"""`desk` command line: ingest, inspect, audit."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import typer
from rich import print as rprint
from rich.table import Table

from nyiso_desk import clock
from nyiso_desk.config import Settings, load_settings
from nyiso_desk.pit import LeakageError, build_information_set
from nyiso_desk.store import Store

app = typer.Typer(
    help="NYISO virtual desk: data layer and point-in-time tooling.", no_args_is_help=True
)
ingest = typer.Typer(
    help="Pull public NYISO, weather and gas data into the store.", no_args_is_help=True
)
app.add_typer(ingest, name="ingest")


def _store() -> tuple[Store, Settings]:
    s = load_settings()
    return Store(s.db_path), s


def _reports(store, settings, verbose: bool):
    from nyiso_desk.ingest.nyiso_reports import ReportsIngestor

    return ReportsIngestor(store, settings, verbose)


def _nyiso(store, settings, verbose: bool):
    from nyiso_desk.ingest.nyiso import NYISOIngestor

    return NYISOIngestor(store, settings, verbose=verbose)


def _print_df(df: pd.DataFrame, title: str, max_rows: int = 40) -> None:
    t = Table(title=title)
    for c in df.columns:
        t.add_column(str(c))
    for _, row in df.head(max_rows).iterrows():
        t.add_row(*[str(v) for v in row.tolist()])
    rprint(t)


def _pad_utc(end: str) -> str:
    """Open-Meteo dates are UTC; pad one day so the last Eastern hours of `end` are covered."""
    return (pd.Timestamp(end) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")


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
def nodes() -> None:
    """List the configured zones."""
    _, s = _store()
    _print_df(
        pd.DataFrame([{"group": n.group, "id": n.id, "name": n.name} for n in s.nodes]),
        f"{s.market.name} zones",
    )


@ingest.command("lmp")
def ingest_lmp(
    market: str = typer.Option("da", help="da | rt5 | rth"),
    start: str = typer.Option(...),
    end: str = typer.Option(...),
    force: bool = False,
    verbose: bool = True,
) -> None:
    store, s = _store()
    ing = _nyiso(store, s, verbose)
    fn = {"da": ing.lmp_da_hourly, "rt5": ing.lmp_rt_5min, "rth": ing.lmp_rt_hourly}[market]
    rprint(f"rows written: {fn(start, end, force=force)}")


@ingest.command("load-forecast")
def ingest_load_forecast(
    start: str = typer.Option(...),
    end: str = typer.Option(...),
    force: bool = False,
    verbose: bool = True,
) -> None:
    """Daily zonal load forecast vintages (dates are publish days)."""
    store, s = _store()
    rprint(f"rows written: {_nyiso(store, s, verbose).load_forecast(start, end, force=force)}")


@ingest.command("btm-solar")
def ingest_btm_solar(
    start: str = typer.Option(...),
    end: str = typer.Option(...),
    force: bool = False,
    verbose: bool = True,
) -> None:
    """Behind-the-meter solar forecast vintages by zone."""
    store, s = _store()
    rprint(f"rows written: {_nyiso(store, s, verbose).btm_solar_forecast(start, end, force=force)}")


@ingest.command("load-actual")
def ingest_load_actual(
    start: str = typer.Option(...),
    end: str = typer.Option(...),
    force: bool = False,
    verbose: bool = True,
) -> None:
    store, s = _store()
    rprint(f"rows written: {_nyiso(store, s, verbose).load_actual_hourly(start, end, force=force)}")


@ingest.command("flows")
def ingest_flows(
    start: str = typer.Option(...),
    end: str = typer.Option(...),
    force: bool = False,
    verbose: bool = True,
) -> None:
    """5-minute interface flows and limits."""
    store, s = _store()
    rprint(f"rows written: {_nyiso(store, s, verbose).interface_flows(start, end, force=force)}")


@ingest.command("constraints")
def ingest_constraints(
    market: str = typer.Option("da", help="da | rt"),
    start: str = typer.Option(...),
    end: str = typer.Option(...),
    force: bool = False,
    verbose: bool = True,
) -> None:
    store, s = _store()
    ing = _nyiso(store, s, verbose)
    fn = {"da": ing.constraints_da_hourly, "rt": ing.constraints_rt_5min}[market]
    rprint(f"rows written: {fn(start, end, force=force)}")


@ingest.command("as-prices")
def ingest_as_prices(
    start: str = typer.Option(...),
    end: str = typer.Option(...),
    force: bool = False,
    verbose: bool = True,
) -> None:
    store, s = _store()
    rprint(
        f"rows written: {_nyiso(store, s, verbose).as_prices_da_hourly(start, end, force=force)}"
    )


@ingest.command("virtuals")
def ingest_virtuals(
    start: str = typer.Option(...),
    end: str = typer.Option(...),
    force: bool = False,
    verbose: bool = True,
) -> None:
    """Scheduled virtual load/supply by zone (P-59) and DAM offered/scheduled totals (P-30)."""
    from nyiso_desk.ingest.nyiso_reports import ReportsIngestor

    store, s = _store()
    ing = ReportsIngestor(store, s, verbose)
    rprint(f"zonal bid load rows written: {ing.zonal_bid_load(start, end, force=force)}")
    rprint(f"DAM energy report rows written: {ing.dam_energy(start, end, force=force)}")


@ingest.command("outages")
def ingest_outages(verbose: bool = True) -> None:
    """Archive NYISO's latest generation-outage forecast (no history is served; run daily)."""
    store, s = _store()
    rprint(f"rows written: {_nyiso(store, s, verbose).gen_outages()}")


@ingest.command("fuel-mix")
def ingest_fuel_mix(
    start: str = typer.Option(...),
    end: str = typer.Option(...),
    force: bool = False,
    verbose: bool = True,
) -> None:
    store, s = _store()
    rprint(f"rows written: {_nyiso(store, s, verbose).fuel_mix(start, end, force=force)}")


@ingest.command("weather")
def ingest_weather(
    start: str = typer.Option(...),
    end: str = typer.Option(...),
    actuals: bool = True,
    forecasts: bool = True,
) -> None:
    """Open-Meteo actuals and archived forecasts for all stations (dates inclusive)."""
    from nyiso_desk.ingest.weather import WeatherIngestor

    store, s = _store()
    w = WeatherIngestor(store, s)
    if actuals:
        rprint(f"actual rows: {w.actuals(start, _pad_utc(end))}")
    if forecasts:
        rprint(f"forecast rows: {w.forecasts(start, _pad_utc(end))}")


@ingest.command("gas")
def ingest_gas(start: str = typer.Option(...), end: str = typer.Option(...)) -> None:
    from nyiso_desk.ingest.gas import GasIngestor

    store, s = _store()
    rprint(f"rows written: {GasIngestor(store, s).henry_hub_daily(start, end)}")


@app.command()
def backfill(
    start: str = typer.Option("2021-01-01"),
    end: str = typer.Option(None),
    rt5: bool = typer.Option(False, help="also pull 5-minute RT prices and flows (large)"),
    verbose: bool = True,
) -> None:
    """The Week-2 backfill in one command. Each step is isolated; failures are reported, not fatal."""
    from nyiso_desk.ingest import backfill as BF

    store, s = _store()
    end = end or str(date.today())
    BF.run(store, s, start, end, rt5=rt5, verbose=verbose, log=_log_step)
    _print_df(store.coverage(), "store coverage")


def _log_step(message: str) -> None:
    name, _, rest = message.partition(": ")
    if " failed: " in message:
        name, _, rest = message.partition(" failed: ")
        rprint(f"[red]{name} failed:[/red] {rest}")
    elif rest:
        rprint(f"[bold]{name}[/bold]: {rest}")
    else:
        rprint(message)


def _comparison_table(comparison: pd.DataFrame) -> Table:
    """The reproduce run beside the full run, in thousands so it fits an 80-column terminal."""
    t = Table(title="this run against the full run, same months, same ladder")
    for col in ("month", "MWh k", "full", "net $k", "full", "$/MWh", "full", "hit", "full"):
        t.add_column(col, justify="left" if col == "month" else "right", no_wrap=True)

    def k(v: float) -> str:
        return "" if pd.isna(v) else f"{v / 1000:,.1f}"

    def f2(v: float) -> str:
        return "" if pd.isna(v) else f"{v:.2f}"

    def pct(v: float) -> str:
        return "" if pd.isna(v) else f"{v:.0%}"

    for _, r in comparison.iterrows():
        t.add_row(
            r["label"],
            k(r["mwh"]),
            k(r["mwh_full"]),
            k(r["pnl"]),
            k(r["pnl_full"]),
            f2(r["pnl_per_mwh"]),
            f2(r["pnl_per_mwh_full"]),
            pct(r["hit_rate"]),
            pct(r["hit_rate_full"]),
        )
    return t


@app.command()
def reproduce(
    months: int = typer.Option(12, help="complete months of hourly feeds to pull"),
    test_months: int = typer.Option(3, help="of those, the last N are backtested month by month"),
    out: str = typer.Option("data/reproduce", help="panel, models, settled bids, comparison"),
    today: str = typer.Option(None, help="YYYY-MM-DD; the window ends at the start of its month"),
    write_reference: bool = typer.Option(
        False, help="instead: write notes/figures/W11-reference.csv from the full run's predictions"
    ),
    price_dir: str = typer.Option(
        "data/model/price", help="full-run predictions, for the reference"
    ),
) -> None:
    """Fresh clone to a backtest on recent months: feeds, panel, models, frozen ladder, comparison."""
    from nyiso_desk import reproduce as R

    if write_reference:
        table = R.write_reference(Path(price_dir))
        rprint(f"{len(table)} months -> {R.REFERENCE}")
        return
    store, s = _store()
    w = R.window(today or date.today(), months, test_months)
    start, end = w.dates()
    rprint(
        f"[bold]window[/bold] {start} to {end}: {months} months of feeds, "
        f"backtest {w.first_test:%b %Y} to {w.last_test:%b %Y} "
        f"({w.training_months} months of history before the first)"
    )
    res = R.run(store, s, w, out_dir=Path(out), log=_log_step)
    m = res["metrics"]
    rprint(_comparison_table(res["comparison"]))
    rprint(
        f"ladder {res['ladder']}; {m['days']} days, Sharpe {m['sharpe']:.2f}, "
        f"hit rate on days {m['hit_rate_days']:.0%}, worst day {m['worst_day_pnl']:,.0f}, "
        f"max drawdown {m['max_drawdown']:,.0f}"
    )
    secs = res["timings"]
    rprint(
        "elapsed: "
        + ", ".join(f"{k} {v / 60:.1f} min" for k, v in secs.items() if k != "total")
        + f"; total {secs['total'] / 60:.1f} min"
    )
    rprint(
        "The full run's models were fit on every month since 2021; this run's saw "
        f"{w.training_months} to {w.training_months + test_months - 1} months. "
        f"Files under {out}/; the full path is `desk backfill`, `desk model build|load|price`, "
        "`desk sim backtest`."
    )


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
        _print_df(summary, "features by publish time", max_rows=80)
        wide = info.wide()
        rprint(wide.iloc[:show, : min(8, wide.shape[1])])
    if not info.outcomes.empty:
        rprint(info.outcomes.head(show))


@app.command()
def audit(
    start: str = typer.Option(...), end: str = typer.Option(None), show_failures: int = 10
) -> None:
    """Build the information set for every operating day in [start, end] and run the leakage audit."""
    store, _ = _store()
    end = end or str(date.today() - timedelta(days=1))
    days = pd.date_range(start, end, freq="D")
    failed: list[tuple[str, str]] = []
    empty_outcomes = 0
    feature_counts: list[int] = []
    for d in days:
        info = build_information_set(store, d.date())
        feature_counts.append(len(info.features))
        if info.outcomes.empty:
            empty_outcomes += 1
        try:
            info.audit()
        except LeakageError as exc:
            failed.append((str(d.date()), str(exc)[:160]))
    rprint(
        f"days audited: {len(days)}   passed: {len(days) - len(failed)}   failed: {len(failed)}   days without outcomes: {empty_outcomes}"
    )
    if feature_counts:
        fc = pd.Series(feature_counts)
        rprint(
            f"feature rows per day: min {int(fc.min())}, median {int(fc.median())}, max {int(fc.max())}, days with zero features: {int((fc == 0).sum())}"
        )
    for d, msg in failed[:show_failures]:
        rprint(f"[red]{d}[/red] {msg}")
    if failed:
        raise typer.Exit(code=1)


research = typer.Typer(
    help="Research notes: compute tables and figures from the store.", no_args_is_help=True
)
app.add_typer(research, name="research")


@research.command("dart")
def research_dart(
    start: str = typer.Option("2021-01-01"),
    end: str = typer.Option("2026-12-01"),
    out: str = typer.Option("notes/figures"),
    zone: str = typer.Option("N.Y.C."),
) -> None:
    """Note A: the day-ahead premium by zone. Writes tables (CSV) and four figures."""
    from nyiso_desk.research import dart as R

    store, _ = _store()
    df = R.load_dart(store, start, end)
    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    R.by_zone_year(df).to_csv(out_dir / "A-by-zone-year.csv", index=False)
    R.tail_contribution(df).to_csv(out_dir / "A-tail-contribution.csv", index=False)
    R.by_hour_season(df, zone).to_csv(out_dir / "A-hour-season.csv", index=False)
    R.monthly(df).to_csv(out_dir / "A-monthly.csv", index=False)
    R.events(df, zone).to_csv(out_dir / "A-events.csv", index=False)
    paths = R.make_figures(df, out_dir, zone_focus=zone)
    rprint(
        f"{len(df):,} zone-hours from {df['interval_start'].min()} to {df['interval_start'].max()}"
    )
    for p in paths:
        rprint(f"wrote {p}")


@research.command("congestion")
def research_congestion(
    start: str = typer.Option("2021-01-01"),
    end: str = typer.Option("2026-12-01"),
    year: int = typer.Option(2026, help="year for the top-days tables"),
    out: str = typer.Option("notes/figures"),
    days: str = typer.Option(
        "", help="comma-separated operating days to narrate with a figure each"
    ),
) -> None:
    """Week 4: price decomposition, binding constraints, interface flows, and narrated days."""
    from nyiso_desk.research import congestion as C

    store, _ = _store()
    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    df = C.load_components(store, start, end)
    C.components_by_zone_year(df).to_csv(out_dir / "W4-components-by-zone-year.csv", index=False)
    pairs = {
        "N.Y.C. - HUD VL": C.pair_spread(df, "N.Y.C.", "HUD VL"),
        "HUD VL - WEST": C.pair_spread(df, "HUD VL", "WEST"),
    }
    pd.concat(C.spread_summary(sp) for sp in pairs.values()).to_csv(
        out_dir / "W4-spread-summary.csv", index=False
    )
    tops = []
    for name, sp in pairs.items():
        for market in ("rt", "da"):
            for largest in (True, False):
                t = C.top_spread_days(sp, year, market=market, n=3, largest=largest)
                t.insert(0, "rank_by", f"{market} {'largest' if largest else 'smallest'}")
                t.insert(0, "pair", name)
                tops.append(t)
    pd.concat(tops).to_csv(out_dir / f"W4-top-days-{year}.csv", index=False)
    for market in ("da", "rt"):
        C.binding_summary(store, start, end, market).to_csv(
            out_dir / f"W4-binding-{market}.csv", index=False
        )
    bm = C.binding_by_month(store, start, end, "da")
    bm.to_csv(out_dir / "W4-binding-by-group-month-da.csv", index=False)
    hourly = C.interface_hourly(store, start, end)
    im = C.interface_monthly(hourly)
    im.to_csv(out_dir / "W4-interface-monthly.csv", index=False)
    ga = pairs["HUD VL - WEST"]
    ce_da = C.binding_hours(store, start, end, "CENTRAL EAST%", "da")
    ce_rt = C.binding_hours(store, start, end, "CENTRAL EAST%", "rt")
    C.spread_by_binding_state(ga, ce_da, ce_rt).to_csv(
        out_dir / "W4-ga-spread-by-central-east-state.csv", index=False
    )
    paths = [
        C.figure_components(df, pairs, out_dir),
        C.figure_binding_by_group(bm, out_dir, "da"),
        C.figure_central_east(
            bm[bm["group"] == "Central East"] if not bm.empty else bm, im, ga, out_dir
        ),
    ]
    for day in [d.strip() for d in days.split(",") if d.strip()]:
        n = C.day_narrative(store, day)
        C.narrative_table(n).to_csv(out_dir / f"W4-day-{day}.csv")
        paths.append(C.figure_day(n, out_dir))
    rprint(f"{len(df):,} zone-hours; {len(hourly):,} interface-hours; wrote {len(paths)} figures")
    for p in paths:
        rprint(f"wrote {p}")


@research.command("chpe")
def research_chpe(
    start: str = typer.Option("2025-05-01", help="twelve months before the line's first full hour"),
    end: str = typer.Option("2026-12-01"),
    out: str = typer.Option("notes/figures"),
) -> None:
    """Note C: CHPE's first year. The line, Zone J before and after, interfaces, constraints."""
    from nyiso_desk.research import chpe as X

    store, _ = _store()
    res = X.run(store, start, end, Path(out))
    cm = res["chpe_monthly"]
    if not cm.empty:
        since = cm[cm["month"] >= res["windows"].start.tz_localize(None)]
        rprint(
            f"CHPE: {since['gwh'].sum():,.0f} GWh over {since['hours'].sum():,} hours since "
            f"{res['windows'].start:%Y-%m-%d}, capacity factor "
            f"{since['gwh'].sum() * 1000 / (since['hours'].sum() * X.CAPACITY_MW):.1%}"
        )
    for _, o in res["outages"].iterrows():
        rprint(
            f"  limit zero {o['start']:%Y-%m-%d %H:%M} to {o['end']:%Y-%m-%d %H:%M}, {o['days']:.1f} days"
        )
    pt = res["periods"].set_index("period")
    for name in pt.index:
        r = pt.loc[name]
        rprint(
            f"  {name}: {int(r['hours']):,} h, cong RT ${r['cong_rt']:.2f}, DA ${r['cong_da']:.2f}; "
            f"J-G RT ${r['jg_rt']:.2f}; J-A RT ${r['ja_rt']:.2f}; DART ${r['dart']:.2f}"
        )
    for p in res["figures"]:
        rprint(f"wrote {p}")


@research.command("virtuals")
def research_virtuals(
    start: str = typer.Option("2021-01-01"),
    end: str = typer.Option("2026-12-01"),
    out: str = typer.Option("notes/figures"),
    zone: str = typer.Option("N.Y.C."),
) -> None:
    """Note B: scheduled virtuals by zone and hour, their gross P&L, convergence, the monitor check."""
    from nyiso_desk.research import virtuals as V

    store, _ = _store()
    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    df = V.load_virtuals(store, start, end)
    prices = V.load_prices(store, start, end)
    V.by_year(df).to_csv(out_dir / "B-by-year.csv", index=False)
    V.by_zone_year(df).to_csv(out_dir / "B-by-zone-year.csv", index=False)
    V.monthly(df).to_csv(out_dir / "B-monthly.csv", index=False)
    V.by_hour(df).to_csv(out_dir / "B-by-hour.csv", index=False)
    V.by_hour(df, zone).to_csv(out_dir / "B-by-hour-focus-zone.csv", index=False)
    V.convergence_by_zone_year(prices).to_csv(out_dir / "B-convergence.csv", index=False)
    V.net_position_vs_dart(df).to_csv(out_dir / "B-net-position-vs-dart.csv", index=False)
    V.offered_vs_scheduled(store, start, end).to_csv(
        out_dir / "B-offered-vs-scheduled.csv", index=False
    )
    V.net_scheduled_load(store, start, end).to_csv(
        out_dir / "B-net-scheduled-load.csv", index=False
    )
    paths = V.make_figures(df, prices, out_dir, zone)
    rprint(f"{len(df):,} zone-hours of scheduled virtuals; wrote {len(paths)} figures")
    for p in paths:
        rprint(f"wrote {p}")


@research.command("day")
def research_day(
    day: str = typer.Option(..., help="operating day, YYYY-MM-DD"),
    out: str = typer.Option("notes/figures"),
    top: int = typer.Option(8, help="constraints to list per market"),
) -> None:
    """Narrate one operating day: prices, spreads, what bound, flows against limits, load miss."""
    from nyiso_desk.research import congestion as C

    store, _ = _store()
    n = C.day_narrative(store, day)
    tbl = C.narrative_table(n)
    keep = [
        c
        for c in (
            "rt_WEST",
            "rt_HUD VL",
            "rt_N.Y.C.",
            "G-A_da",
            "G-A_rt",
            "J-G_da",
            "J-G_rt",
            "CE_flow",
            "CE_limit",
            "DS_flow",
            "DS_limit",
            "CHPE_flow",
            "load_act",
            "load_fcst",
        )
        if c in tbl.columns
    ]
    print(f"{day}: hour by hour (ET)")
    print(tbl[keep].to_string())
    for market in ("da", "rt"):
        c = n[f"constraints_{market}"]
        if c.empty:
            rprint(f"[yellow]no {market.upper()} constraint rows stored for {day}[/yellow]")
            continue
        c = c.sort_values("sum_abs_sp", ascending=False).head(top)
        _print_df(
            c[["facility", "group", "hours", "mean_abs_sp", "max_abs_sp"]].round(1),
            f"{market.upper()} binding constraints, by hour-weighted shadow price",
        )
    ld = n["load"]
    if not ld.empty:
        rprint(
            f"load: peak actual {ld['load_act'].max():,.0f} MW; pre-close forecast miss "
            f"mean {ld['miss_mw'].mean():+,.0f} MW, worst hour {ld['miss_mw'].min():+,.0f} MW"
        )
    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    rprint(f"wrote {C.figure_day(n, out_dir)}")


model = typer.Typer(
    help="Week 6 forecast models: feature panel, baselines, walk-forward LightGBM, scoring.",
    no_args_is_help=True,
)
app.add_typer(model, name="model")

MODEL_DIR = "data/model"


def _panel(path: Path) -> pd.DataFrame:
    if not path.exists():
        rprint(f"[red]no panel at {path}; run `desk model build` first[/red]")
        raise typer.Exit(code=1)
    return pd.read_parquet(path)


def _with_own_load(panel: pd.DataFrame, load_dir: Path) -> pd.DataFrame:
    from nyiso_desk.model.lgbm import with_own_load

    return with_own_load(panel, load_dir)


@model.command("build")
def model_build(
    start: str = typer.Option("2021-01-01"),
    end: str = typer.Option("2026-12-01"),
    out: str = typer.Option(f"{MODEL_DIR}/panel.parquet"),
    check_days: str = typer.Option("2026-07-15,2025-01-21", help="cross-check against pit"),
) -> None:
    """Build the point-in-time feature panel (one row per day, hour, zone) and cache it."""
    from nyiso_desk.model.features import build_panel, crosscheck, feature_columns

    store, _ = _store()
    panel = build_panel(store, start, end, log=lambda m: rprint(f"  {m}"))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    panel.to_parquet(out, index=False)
    rprint(f"panel {panel.shape[0]:,} rows x {len(feature_columns(panel))} features -> {out}")
    for d in [x for x in check_days.split(",") if x]:
        cc = crosscheck(store, panel, d)
        worst = cc["max_abs_diff"].max() if not cc.empty else float("nan")
        rprint(f"cross-check vs pit.build_information_set on {d}: max |diff| = {worst:.4f}")


@model.command("load")
def model_load(
    panel_path: str = typer.Option(f"{MODEL_DIR}/panel.parquet", "--panel"),
    out: str = typer.Option(f"{MODEL_DIR}/load"),
    first: str = typer.Option("2022-01-01"),
    last: str = typer.Option("2026-11-01"),
    resume: bool = typer.Option(True),
) -> None:
    """Walk-forward own zonal load forecast from archived weather (no NYISO forecast as input)."""
    from nyiso_desk.model.features import LOAD_MODEL_FEATURES
    from nyiso_desk.model.lgbm import LOAD_PARAMS, LOAD_ROUNDS, walk_forward

    panel = _panel(Path(panel_path))
    pred = walk_forward(
        panel,
        LOAD_MODEL_FEATURES,
        "load_act",
        Path(out),
        LOAD_PARAMS,
        LOAD_ROUNDS,
        quantiles=None,
        first_test=first,
        last_test=last,
        carry=("lf",),
        resume=resume,
        log=rprint,
    )
    rprint(f"{len(pred):,} zone-hours of own load forecast in {out}")


@model.command("price")
def model_price(
    panel_path: str = typer.Option(f"{MODEL_DIR}/panel.parquet", "--panel"),
    load_dir: str = typer.Option(f"{MODEL_DIR}/load"),
    out: str = typer.Option(f"{MODEL_DIR}/price"),
    first: str = typer.Option("2022-01-01"),
    last: str = typer.Option("2026-11-01"),
    resume: bool = typer.Option(True),
) -> None:
    """Walk-forward LightGBM quantile regression (q05..q95) of hourly RT LBMP by zone."""
    from nyiso_desk.model.features import feature_columns
    from nyiso_desk.model.lgbm import PRICE_PARAMS, PRICE_ROUNDS, walk_forward

    panel = _with_own_load(_panel(Path(panel_path)), Path(load_dir))
    features = feature_columns(panel)
    rprint(
        f"{len(features)} features; own load forecast {'in' if 'own_lf' in features else 'absent'}"
    )
    pred = walk_forward(
        panel,
        features,
        "rt",
        Path(out),
        PRICE_PARAMS,
        PRICE_ROUNDS,
        first_test=first,
        last_test=last,
        resume=resume,
        log=rprint,
    )
    rprint(f"{len(pred):,} zone-hours of quantile forecasts in {out}")


@model.command("leakage")
def model_leakage(
    panel_path: str = typer.Option(f"{MODEL_DIR}/panel.parquet", "--panel"),
    load_dir: str = typer.Option(f"{MODEL_DIR}/load"),
    price_dir: str = typer.Option(f"{MODEL_DIR}/price"),
    out: str = typer.Option(f"{MODEL_DIR}/leakage"),
    months: str = typer.Option("2022-07,2023-01,2024-01,2025-01,2026-01,2026-07"),
    figures: str = typer.Option("notes/figures"),
    seed: int = typer.Option(7),
) -> None:
    """Shuffle-the-target test: refit chosen months with the training target permuted.

    A pipeline that leaks the target through its features keeps its skill; an honest one falls
    to the level of a climatology. Writes W8-leakage.csv next to the figures.
    """
    from nyiso_desk.model import evaluate as E
    from nyiso_desk.model.baselines import BASELINES, baseline_quantiles
    from nyiso_desk.model.features import feature_columns
    from nyiso_desk.model.lgbm import PRICE_PARAMS, PRICE_ROUNDS, read_predictions, walk_forward
    from nyiso_desk.sim.risk import leakage_figure

    panel = _with_own_load(_panel(Path(panel_path)), Path(load_dir))
    features = feature_columns(panel)
    for m in months.split(","):
        first = f"{m.strip()}-01"
        walk_forward(
            panel,
            features,
            "rt",
            Path(out),
            PRICE_PARAMS,
            PRICE_ROUNDS,
            first_test=first,
            last_test=first,
            shuffle_seed=seed,
            log=rprint,
        )
    shuffled = E.score_rows(read_predictions(Path(out)))
    real = E.score_rows(read_predictions(Path(price_dir)))
    keys = ["zone", "day", "hour"]
    real = real.merge(shuffled[keys], on=keys)
    baselines = {
        name: E.score_rows(baseline_quantiles(panel, name)).merge(shuffled[keys], on=keys)
        for name in BASELINES
    }
    cmp = E.compare(real, baselines | {"shuffled": shuffled}, ["month"])
    cmp = cmp.rename(columns={"cov90_model": "cov90_real"})
    cmp["cov90_shuffled"] = (
        shuffled.assign(month=pd.to_datetime(shuffled["day"]).dt.to_period("M").dt.to_timestamp())
        .groupby("month")["in90"]
        .mean()
        .reindex(pd.to_datetime(cmp["month"]))
        .to_numpy()
    )
    fig_dir = Path(figures)
    fig_dir.mkdir(parents=True, exist_ok=True)
    cmp.to_csv(fig_dir / "W8-leakage.csv", index=False)
    rprint(f"wrote {leakage_figure(cmp, fig_dir)}")
    cols = [c for c in cmp.columns if c.startswith("pinball_")] + ["cov90_real", "cov90_shuffled"]
    rprint("pinball by month: the real model, the shuffled-target model and the baselines")
    print(cmp[["month"] + cols].round(3).to_string(index=False))
    worst = cmp["skill_vs_shuffled"].min()
    rprint(
        f"minimum skill of the real model over the shuffled one: {worst:.3f}; "
        f"shuffled model against seasonal: {(1 - cmp['pinball_shuffled'] / cmp['pinball_seasonal']).mean():.3f} "
        "(a leak would show here as positive skill)"
    )


@model.command("evaluate")
def model_evaluate(
    panel_path: str = typer.Option(f"{MODEL_DIR}/panel.parquet", "--panel"),
    price_dir: str = typer.Option(f"{MODEL_DIR}/price"),
    load_dir: str = typer.Option(f"{MODEL_DIR}/load"),
    out: str = typer.Option("notes/figures"),
    example_day: str = typer.Option("2026-07-01"),
    example_zone: str = typer.Option("N.Y.C."),
) -> None:
    """Score the walk-forward forecasts against the baselines; write W6-*.csv and figures."""
    from nyiso_desk.model import evaluate as E
    from nyiso_desk.model.baselines import BASELINES, baseline_quantiles
    from nyiso_desk.model.lgbm import read_importance, read_predictions

    panel = _panel(Path(panel_path))
    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    pred = read_predictions(Path(price_dir))
    if pred.empty:
        rprint(f"[red]no predictions in {price_dir}[/red]")
        raise typer.Exit(code=1)
    model_scored = E.score_rows(pred)
    first_day, last_day = model_scored["day"].min(), model_scored["day"].max()
    window = panel[(panel["day"] >= first_day) & (panel["day"] <= last_day)]
    baselines = {
        name: E.score_rows(baseline_quantiles(panel, name)).query("day >= @first_day")
        for name in BASELINES
    }
    for by, label in (
        (["zone"], "zone"),
        (["year"], "year"),
        (["zone", "year"], "zone-year"),
        (["block"], "block"),
        (["hour"], "hour"),
        (["month"], "month"),
    ):
        E.compare(model_scored, baselines, by).to_csv(
            out_dir / f"W6-compare-{label}.csv", index=False
        )
    E.reliability(model_scored, by=["year"]).to_csv(
        out_dir / "W6-reliability-year.csv", index=False
    )
    E.reliability(model_scored, by=["zone"]).to_csv(
        out_dir / "W6-reliability-zone.csv", index=False
    )
    E.reliability(model_scored, by=["block"]).to_csv(
        out_dir / "W6-reliability-block.csv", index=False
    )
    E.summarize(model_scored, ["zone", "year"]).to_csv(
        out_dir / "W6-model-zone-year.csv", index=False
    )
    importance = read_importance(Path(price_dir))
    importance.to_csv(out_dir / "W6-importance.csv", index=False)
    load_pred = read_predictions(Path(load_dir))
    load_by_zone = pd.DataFrame()
    if not load_pred.empty:
        load_by_zone = E.load_scores(load_pred, window, ["zone"])
        load_by_zone.to_csv(out_dir / "W6-load-by-zone.csv", index=False)
        E.load_scores(load_pred, window, ["zone", "year"]).to_csv(
            out_dir / "W6-load-by-zone-year.csv", index=False
        )
        E.load_scores(load_pred, window, ["block"]).to_csv(
            out_dir / "W6-load-by-block.csv", index=False
        )
    cz = E.compare(model_scored, baselines, ["zone"])
    skill_cols = [c for c in cz.columns if c.startswith("skill_vs_")]
    show = cz[["zone", "n"] + [c for c in cz.columns if c.startswith("pinball_")] + skill_cols]
    show = show.rename(columns=lambda c: c.replace("pinball_", "pb_").replace("skill_vs_", "sk_"))
    rprint("pinball loss (pb_, USD/MWh) and skill (sk_) by zone, model against each baseline")
    print(show.round(3).to_string(index=False))
    worst = cz[skill_cols].min().min()
    rprint(
        f"minimum skill over zones and baselines: {worst:.3f} {'[green]beats every baseline on every zone[/green]' if worst > 0 else '[red]a baseline wins somewhere[/red]'}"
    )
    paths = E.make_figures(
        model_scored, baselines, importance, load_by_zone, out_dir, example_day, example_zone
    )
    for p in paths:
        rprint(f"wrote {p}")


sim = typer.Typer(
    help="Week 7: bids from the quantiles, clearing against DA, settlement on RT, paper P&L.",
    no_args_is_help=True,
)
app.add_typer(sim, name="sim")
SIM_DIR = "data/sim"


def _predictions(price_dir: str) -> pd.DataFrame:
    from nyiso_desk.model.lgbm import read_predictions

    pred = read_predictions(Path(price_dir))
    if pred.empty:
        rprint(f"[red]no predictions in {price_dir}; run `desk model price` first[/red]")
        raise typer.Exit(code=1)
    pred["day"] = pd.to_datetime(pred["day"])
    return pred


@sim.command("backtest")
def sim_backtest(
    price_dir: str = typer.Option(f"{MODEL_DIR}/price"),
    out: str = typer.Option(SIM_DIR, help="settled bids and the daily P&L"),
    figures: str = typer.Option("notes/figures", help="W7-*.csv tables and figures"),
    charge: float = typer.Option(0.5, help="$/MWh on every cleared MWh"),
    budget: float = typer.Option(250.0, help="$ of CVaR(95%) per step and zone-hour"),
    cap: float = typer.Option(5.0, help="MW per step"),
    first: str = typer.Option("2022-01-01"),
    last: str = typer.Option("2026-11-30"),
) -> None:
    """Ladder from the walk-forward quantiles, cleared against DA, settled on RT, scored."""
    from nyiso_desk.sim import backtest as B
    from nyiso_desk.sim.ladder import Ladder, build_bids

    pred = _predictions(price_dir)
    pred = pred[(pred["day"] >= pd.Timestamp(first)) & (pred["day"] <= pd.Timestamp(last))]
    ladder = Ladder(charge=charge, budget=budget, mw_cap=cap)
    rprint(f"ladder: {ladder.to_dict()}")
    bids = build_bids(pred, ladder)
    settled = B.settle_bids(bids, ladder.charge)
    daily = B.daily_pnl(settled)
    m = B.metrics(daily, settled)
    out_dir, fig_dir = Path(out), Path(figures)
    out_dir.mkdir(parents=True, exist_ok=True)
    fig_dir.mkdir(parents=True, exist_ok=True)
    settled.to_parquet(out_dir / "settled.parquet", index=False)
    daily.to_csv(out_dir / "daily.csv", index=False)
    pd.Series(m, name="value").rename_axis("metric").to_csv(fig_dir / "W7-metrics.csv")
    for by, label in (
        (["year"], "year"),
        (["side"], "side"),
        (["side", "level"], "level"),
        (["zone"], "zone"),
        (["zone", "side"], "zone-side"),
        (["zone", "year"], "zone-year"),
        (["block"], "block"),
        (["hour"], "hour"),
        (["season"], "season"),
        (["outcome"], "outcome"),
        (["year", "outcome"], "year-outcome"),
        (["side", "outcome"], "side-outcome"),
        (["month"], "month"),
    ):
        B.attribution(settled, by).to_csv(fig_dir / f"W7-by-{label}.csv", index=False)
    B.adverse_selection(settled).to_csv(fig_dir / "W7-adverse-selection.csv", index=False)
    B.worst_days(settled, daily).to_csv(fig_dir / "W7-worst-days.csv", index=False)
    try:
        from nyiso_desk.research.virtuals import by_year, load_virtuals

        store, _ = _store()
        end = (pd.Timestamp(last) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
        crowd = by_year(load_virtuals(store, first, end))
        B.crowd_comparison(settled, crowd).to_csv(fig_dir / "W7-crowd.csv", index=False)
    except Exception as e:  # noqa: BLE001 - the comparison is optional
        rprint(f"[yellow]crowd comparison skipped: {e}[/yellow]")
    keys = [
        "days",
        "total_pnl",
        "total_mwh",
        "pnl_per_mwh",
        "gross_per_mwh",
        "clear_rate",
        "hit_rate_steps",
        "hit_rate_days",
        "sharpe",
        "max_drawdown",
        "drawdown_days",
        "worst_day",
        "worst_day_pnl",
        "tail_pnl_share",
        "top1pct_days_share",
    ]
    rprint("headline, net of charges, all zones")
    for k in keys:
        v = m[k]
        print(f"  {k:<20} {v:,.3f}" if isinstance(v, float) else f"  {k:<20} {v}")
    rprint("by year")
    print(
        B.attribution(settled, ["year"])[["year", "n", "mwh", "pnl", "pnl_per_mwh", "hit_rate"]]
        .round(2)
        .to_string(index=False)
    )
    rprint("by side and level")
    print(
        B.adverse_selection(settled)[
            [
                "side",
                "level",
                "clear_rate",
                "nominal_p_in_money",
                "realised_p_in_money",
                "rt_minus_median_all",
                "rt_minus_median_cleared",
                "pnl_per_mwh",
            ]
        ]
        .round(3)
        .to_string(index=False)
    )
    for p in B.make_figures(settled, daily, fig_dir):
        rprint(f"wrote {p}")


@sim.command("bids")
def sim_bids(
    day: str = typer.Option(..., help="operating day, YYYY-MM-DD"),
    price_dir: str = typer.Option(f"{MODEL_DIR}/price"),
    out: str = typer.Option(f"{SIM_DIR}/bids", help="folder for <day>.csv"),
    live: bool = typer.Option(True, help="the frozen ladder in desk.yaml; --no-live for Week 7's"),
) -> None:
    """Write the bid sheet for one day from its quantiles: zone, hour, side, level, price, mw."""
    from nyiso_desk.sim.ladder import Ladder, bid_file, build_bids, load_ladder

    pred = _predictions(price_dir)
    pred = pred[pred["day"] == pd.Timestamp(day)]
    if pred.empty:
        rprint(f"[red]no quantiles for {day}[/red]")
        raise typer.Exit(code=1)
    ladder = load_ladder() if live else Ladder()
    rprint(f"ladder: {ladder.to_dict()}")
    sheet = bid_file(build_bids(pred, ladder), day)
    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{day}.csv"
    sheet.to_csv(path, index=False)
    mw = sheet.groupby("side")["mw"].sum()
    rprint(
        f"wrote {path}: {len(sheet)} steps, "
        f"{mw.get('VS', 0):,.1f} MW virtual supply and {mw.get('VL', 0):,.1f} MW virtual load "
        "summed over hours"
    )


@sim.command("risk")
def sim_risk(
    price_dir: str = typer.Option(f"{MODEL_DIR}/price"),
    out: str = typer.Option(SIM_DIR),
    figures: str = typer.Option("notes/figures", help="W8-*.csv tables and figures"),
    charge: float = typer.Option(0.5),
    min_mwh_per_day: float = typer.Option(300.0, help="volume floor for a grid candidate"),
) -> None:
    """Week 8: regimes, charge and clearing sensitivity, the tail bound, the configuration grid."""
    from nyiso_desk.sim import backtest as B
    from nyiso_desk.sim import risk as R
    from nyiso_desk.sim.ladder import Ladder, build_bids

    pred = _predictions(price_dir)
    fig_dir = Path(figures)
    fig_dir.mkdir(parents=True, exist_ok=True)
    base = Ladder(charge=charge)
    settled = B.settle_bids(build_bids(pred, base), charge)
    regimes = R.regime_table(settled)
    regimes.to_csv(fig_dir / "W8-regimes.csv", index=False)
    rprint("regimes, Week 7 ladder")
    print(
        regimes[
            ["regime", "days", "total_mwh", "total_pnl", "pnl_per_mwh", "sharpe", "max_drawdown"]
        ]
        .round(2)
        .to_string(index=False)
    )
    charges = R.charge_sensitivity(pred, base)
    charges.to_csv(fig_dir / "W8-charges.csv", index=False)
    rprint("charges")
    print(
        charges[["charge", "clear_rate", "total_mwh", "total_pnl", "pnl_per_mwh", "sharpe"]]
        .round(3)
        .to_string(index=False)
    )
    clearing = R.clearing_sensitivity(pred, base)
    clearing.to_csv(fig_dir / "W8-clearing.csv", index=False)
    rprint("clearing")
    print(
        clearing[
            ["test", "value", "share_of_cleared_affected", "total_pnl", "pnl_per_mwh", "sharpe"]
        ]
        .round(3)
        .to_string(index=False)
    )
    summary, tail_daily = R.tail_bound(settled)
    summary.rename_axis("metric").to_csv(fig_dir / "W8-tail-bound.csv")
    tail_daily.to_csv(Path(out) / "tail-daily.csv", index=False)
    rprint("tail bound")
    print(summary.to_string())
    grid = R.configuration_grid(pred, charge=charge, min_mwh_per_day=min_mwh_per_day)
    grid.drop(columns=["ladder"]).to_csv(fig_dir / "W8-grid.csv", index=False)
    rprint("configuration grid, selected on 2022-2023, reported on 2024-Nov 2026")
    show = grid[
        [
            "sides",
            "levels",
            "margin",
            "sizing",
            "eligible",
            "selected",
            "dev_mwh_per_day",
            "dev_pnl_per_mwh",
            "dev_sharpe",
            "hold_mwh_per_day",
            "hold_pnl_per_mwh",
            "hold_sharpe",
            "hold_max_drawdown",
        ]
    ]
    print(show.round(2).to_string(index=False))
    chosen = R.selected_ladder(grid)
    rprint(f"[green]selected ladder[/green]: {chosen.to_dict()}")
    rprint("desk.yaml block:")
    print("ladder:")
    for k, v in chosen.to_dict().items():
        print(f"  {k}: {list(v) if isinstance(v, tuple) else v}")
    for p in R.make_figures(regimes, charges, tail_daily, grid, fig_dir):
        rprint(f"wrote {p}")


@sim.command("alpha")
def sim_alpha(
    price_dir: str = typer.Option(f"{MODEL_DIR}/price"),
    figures: str = typer.Option("notes/figures", help="W12-*.csv tables and figures"),
    first: str = typer.Option("2022-01-01"),
    last: str = typer.Option("2026-11-30"),
    draws: int = typer.Option(10_000, help="bootstrap resamples"),
) -> None:
    """Week 12: is the frozen ladder's P&L luck, and is it more than selling the premium blind?"""
    from nyiso_desk.sim import alpha as A
    from nyiso_desk.sim import backtest as B
    from nyiso_desk.sim.ladder import build_bids, load_ladder

    pred = _predictions(price_dir)
    pred = pred[(pred["day"] >= pd.Timestamp(first)) & (pred["day"] <= pd.Timestamp(last))]
    ladder = load_ladder()
    rprint(f"ladder: {ladder.to_dict()}")
    daily = B.daily_pnl(B.settle_bids(build_bids(pred, ladder), ladder.charge))
    store, _ = _store()
    bench = A.premium_benchmark(store, first, last, ladder.charge)
    res = A.run(daily, bench, draws=draws)
    fig_dir = Path(figures)
    fig_dir.mkdir(parents=True, exist_ok=True)
    res["significance"].to_csv(fig_dir / "W12-significance.csv", index=False)
    res["alpha"].to_csv(fig_dir / "W12-alpha.csv", index=False)
    res["monthly"].to_csv(fig_dir / "W12-monthly.csv", index=False)
    rprint("significance of the mean daily P&L, one-sided")
    print(
        res["significance"][
            [
                "window",
                "days",
                "total_pnl",
                "sharpe",
                "t_stat",
                "p_normal",
                "p_bootstrap_days",
                "p_bootstrap_months",
                "skew",
                "kurtosis",
            ]
        ]
        .round(4)
        .to_string(index=False)
    )
    rprint("alpha over selling 1 MW of virtual supply in every zone-hour")
    print(
        res["alpha"][
            [
                "window",
                "benchmark_total",
                "benchmark_sharpe",
                "correlation",
                "beta",
                "beta_blind",
                "alpha_daily",
                "alpha_annual",
                "alpha_t",
                "p_alpha",
            ]
        ]
        .round(3)
        .to_string(index=False)
    )
    for p in A.make_figures(res, fig_dir):
        rprint(f"wrote {p}")


@app.command()
def smoke() -> None:
    """Make one tiny call per source. No key needed for NYISO or weather."""
    store, s = _store()
    rprint(
        f"market {s.market.name}, close {s.market.da_close[0]:02d}:{s.market.da_close[1]:02d} ET on D-1   EIA_API_KEY: {'set' if s.eia_api_key else '[yellow]missing (optional)[/yellow]'}"
    )
    from nyiso_desk.ingest.weather import WeatherIngestor

    d = (date.today() - timedelta(days=3)).isoformat()
    n = _nyiso(store, s, False).lmp_da_hourly(
        d, (date.today() - timedelta(days=2)).isoformat(), force=True
    )
    rprint(f"NYISO DA zonal prices for {d}: [green]{n} rows[/green]")
    n = WeatherIngestor(store, s).forecasts(d, d)
    rprint(f"Open-Meteo archived forecasts for {d}: [green]{n} rows[/green]")
    rprint(
        f"next DA close you are modeling against: {clock.da_close(date.today() + timedelta(days=1))}"
    )


if __name__ == "__main__":
    app()


live = typer.Typer(
    help="Week 9: the live desk. Monthly refit, the 03:30 bids job, the 11:30 results job, the dashboard.",
    no_args_is_help=True,
)
app.add_typer(live, name="live")


def _live_root(dry_run: bool) -> Path:
    from nyiso_desk.config import PROJECT_ROOT

    return PROJECT_ROOT / "data" / "live" / "dry-run" if dry_run else PROJECT_ROOT


@live.command("train")
def live_train(
    month: str = typer.Option(..., help="YYYY-MM: fit on every panel row before the first of it"),
    panel_path: str = typer.Option(f"{MODEL_DIR}/panel.parquet", "--panel"),
    load_dir: str = typer.Option(f"{MODEL_DIR}/load"),
    out: str = typer.Option("models"),
) -> None:
    """Monthly refit of the live model on the full local panel; writes models/YYYY-MM to commit."""
    from nyiso_desk.live.models import train_month

    panel = _with_own_load(_panel(Path(panel_path)), Path(load_dir))
    folder = train_month(panel, month, Path(out), log=rprint)
    files = sorted(folder.iterdir())
    size = sum(p.stat().st_size for p in files)
    rprint(f"wrote {folder}: {len(files)} files, {size / 1e6:.1f} MB")


@live.command("bids")
def live_bids(
    day: str = typer.Option(None, help="operating day YYYY-MM-DD; default tomorrow, Eastern"),
    force: bool = typer.Option(False, help="ignore the clock and overwrite an existing sheet"),
    dry_run: bool = typer.Option(False, help="write under data/live/dry-run, not bids/ and live/"),
) -> None:
    """The 03:30 ET job: feeds, panel, model, ladder, bids/YYYY-MM-DD.csv."""
    from nyiso_desk.live.desk import run_bids

    r = run_bids(day=day, root=_live_root(dry_run), force=force, log=rprint)
    r.github_output()
    rprint(f"[bold]{r.status}[/bold] {r.day}: {r.detail}")


@live.command("results")
def live_results(
    day: str = typer.Option(
        None, help="operating day whose DA results post today; default tomorrow"
    ),
    force: bool = typer.Option(False, help="ignore the clock"),
    dry_run: bool = typer.Option(False, help="work under data/live/dry-run"),
) -> None:
    """The 11:30 ET job: DA results for the day, settlement of earlier days, the dashboard."""
    from nyiso_desk.live.desk import run_results

    r = run_results(day=day, root=_live_root(dry_run), force=force, log=rprint)
    r.github_output()
    rprint(f"[bold]{r.status}[/bold] {r.day}: {r.detail}")


@live.command("dashboard")
def live_dashboard(dry_run: bool = False) -> None:
    """Rebuild live/README.md, live/track-record.csv and the figures from the committed files."""
    from nyiso_desk.live.dashboard import build_dashboard
    from nyiso_desk.live.desk import Paths, load_live_config

    rprint(f"wrote {build_dashboard(Paths(_live_root(dry_run)), load_live_config())}")


@live.command("weekly")
def live_weekly(
    week_ending: str = typer.Option(
        "", help="Sunday of the week to write (YYYY-MM-DD); default: every complete week"
    ),
    dry_run: bool = typer.Option(False, help="read and write under data/live/dry-run"),
) -> None:
    """Write the weekly desk notes (notes/weekly/YYYY-MM-DD.md) from the live files."""
    from nyiso_desk.live import weekly as W
    from nyiso_desk.live.desk import Paths

    root = _live_root(dry_run)
    paths = Paths(root)
    out_dir = root / W.WEEKLY_DIR
    if week_ending:
        paths_written = [W.write_weekly(paths, clock.parse_day(week_ending), out_dir=out_dir)]
    else:
        paths_written = W.write_all(paths, out_dir=out_dir)
    if not paths_written:
        rprint("no complete week yet")
    for q in paths_written:
        rprint(f"wrote {q}")


@live.command("status")
def live_status(dry_run: bool = False) -> None:
    """The track record and the clean-day streak, from the committed files."""
    from nyiso_desk.live.dashboard import clean_streak, load_runs, track_record
    from nyiso_desk.live.desk import Paths

    paths = Paths(_live_root(dry_run))
    t = track_record(paths)
    if t.empty:
        rprint("no operating days yet")
    else:
        cols = ["day", "status", "before_close", "n_bids", "n_cleared", "mwh", "pnl", "coverage90"]
        print(t[cols].tail(14).to_string(index=False))
        rprint(f"consecutive clean days: {clean_streak(t)} of 5")
    runs = load_runs(paths)
    if not runs.empty:
        print(
            runs.tail(8)[["job", "operating_day", "started_et", "status", "detail"]].to_string(
                index=False
            )
        )
