"""The live desk, one operating day at a time.

Three jobs, all idempotent, all honest about the clock:

* bids (03:30 ET on D-1): pull the feed window, build the panel for D under the cutoff rules the
  backtest used, predict with the month's committed model, ladder with the frozen desk.yaml
  ladder, write bids/D.csv and live/forecasts/D.csv. The job records when it finished: a sheet
  finished after the 05:00 close is written but marked late, and a day whose required features
  are all missing is a stand-down with an empty sheet.
* results (11:30 ET on D-1): the DA LBMP for D against the sheet, which steps cleared and how
  far in the money, with the virtual MW the market scheduled in the same zone-hour; then settle
  every earlier day whose RT is complete and not yet settled, on the hourly integrated RT LBMP
  at the Schedule 1 charge in desk.yaml.
* dashboard: the track record and figures from the committed files alone, so anyone can rebuild
  it from the repository.

Everything the desk writes is relative to a root, the repository by default: bids/, and under
live/: forecasts, results, settled, feeds, runs.csv, track-record.csv, README.md, figures.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from nyiso_desk import clock
from nyiso_desk.config import DEFAULT_CONFIG, PROJECT_ROOT, TZ, _read_yaml, load_settings
from nyiso_desk.model.baselines import QUANTILES, qcol
from nyiso_desk.sim.ladder import BID_COLUMNS, bid_file, build_bids, load_ladder

Q_COLUMNS = [qcol(q) for q in QUANTILES]
FORECAST_COLUMNS = ["zone", "hour", "interval_start", "lf", "own_lf"] + Q_COLUMNS
RUN_COLUMNS = [
    "job",
    "operating_day",
    "started_et",
    "finished_et",
    "seconds",
    "status",
    "detail",
    "trigger",
    "model_month",
    "n_bids",
    "before_close",
]
LOOKBACK_DAYS = 10  # how far back the results job heals missing results and settlements


@dataclass(frozen=True)
class LiveConfig:
    window_days: int = 45
    bids_window: tuple[str, str] = ("03:15", "04:50")
    results_window: tuple[str, str] = ("11:00", "14:00")
    settlement_charge: float = 0.1333
    required_features: tuple[str, ...] = ("lf", "da_lag1", "rt_lag2", "temp")
    models_dir: str = "models"
    store_path: str = "data/live/live.duckdb"


def load_live_config(config_path: Path | None = None) -> LiveConfig:
    """The `live:` block of desk.yaml; absent keys keep the defaults, unknown keys are an error."""
    cfg = _read_yaml(config_path or DEFAULT_CONFIG).get("live") or {}
    unknown = sorted(set(cfg) - set(LiveConfig.__dataclass_fields__))
    if unknown:
        raise KeyError(f"unknown live keys in desk.yaml: {unknown}")
    kw = {k: tuple(v) if isinstance(v, list) else v for k, v in cfg.items()}
    return LiveConfig(**kw)  # type: ignore[arg-type]


# -- clock -------------------------------------------------------------------------------------
def now_et() -> pd.Timestamp:
    return pd.Timestamp.now(tz=TZ)


def _minutes(hhmm: str) -> int:
    hh, mm = str(hhmm).split(":")
    return int(hh) * 60 + int(mm)


def in_window(now: pd.Timestamp, window: tuple[str, str]) -> bool:
    """Whether the Eastern wall clock of `now` is inside [window[0], window[1])."""
    t = now.tz_convert(TZ)
    m = t.hour * 60 + t.minute
    return _minutes(window[0]) <= m < _minutes(window[1])


def operating_day_for(now: pd.Timestamp) -> date:
    """The jobs run on D-1: bids before the close for D, results when D's DA posts."""
    return (now.tz_convert(TZ) + pd.Timedelta(days=1)).date()


def trigger() -> str:
    """What started the run: `outside-cron` when an outside scheduler dispatched it (DESK_TRIGGER),
    otherwise GitHub's event name (`schedule`, `workflow_dispatch`), or `local`."""
    return os.environ.get("DESK_TRIGGER") or os.environ.get("GITHUB_EVENT_NAME", "local")


# -- files -------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Paths:
    root: Path = PROJECT_ROOT

    @property
    def bids_dir(self) -> Path:
        return self.root / "bids"

    @property
    def live(self) -> Path:
        return self.root / "live"

    @property
    def runs(self) -> Path:
        return self.live / "runs.csv"

    @property
    def track(self) -> Path:
        return self.live / "track-record.csv"

    @property
    def readme(self) -> Path:
        return self.live / "README.md"

    @property
    def figures(self) -> Path:
        return self.live / "figures"

    def bids(self, day) -> Path:
        return self.bids_dir / f"{clock.parse_day(day)}.csv"

    def forecasts(self, day) -> Path:
        return self.live / "forecasts" / f"{clock.parse_day(day)}.csv"

    def results(self, day) -> Path:
        return self.live / "results" / f"{clock.parse_day(day)}.csv"

    def settled(self, day) -> Path:
        return self.live / "settled" / f"{clock.parse_day(day)}.csv"

    def feeds(self, day) -> Path:
        return self.live / "feeds" / f"{clock.parse_day(day)}.csv"

    @staticmethod
    def _days(folder: Path) -> list[date]:
        out = []
        for p in sorted(folder.glob("????-??-??.csv")):
            try:
                out.append(pd.Timestamp(p.stem).date())
            except ValueError:
                continue
        return out

    def sheet_days(self) -> list[date]:
        return self._days(self.bids_dir)

    def results_days(self) -> list[date]:
        return self._days(self.live / "results")

    def settled_days(self) -> list[date]:
        return self._days(self.live / "settled")


def _write_csv(df: pd.DataFrame, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return path


# -- run records -------------------------------------------------------------------------------
@dataclass
class RunResult:
    job: str
    day: date
    status: str
    detail: str
    started: pd.Timestamp
    finished: pd.Timestamp | None = None
    model_month: str = ""
    n_bids: int = 0
    before_close: bool | None = None
    alert: str = ""

    def row(self) -> dict:
        fin = self.finished or now_et()
        return {
            "job": self.job,
            "operating_day": str(self.day),
            "started_et": self.started.tz_convert(TZ).strftime("%Y-%m-%d %H:%M:%S"),
            "finished_et": fin.tz_convert(TZ).strftime("%Y-%m-%d %H:%M:%S"),
            "seconds": round((fin - self.started).total_seconds(), 1),
            "status": self.status,
            "detail": self.detail,
            "trigger": trigger(),
            "model_month": self.model_month,
            "n_bids": self.n_bids,
            "before_close": "" if self.before_close is None else str(self.before_close),
        }

    def github_output(self) -> None:
        """Hand status, day, detail and alert to the workflow through $GITHUB_OUTPUT."""
        path = os.environ.get("GITHUB_OUTPUT")
        if not path:
            return
        fields = {
            "status": self.status,
            "day": str(self.day),
            "detail": self.detail.replace("\n", " "),
            "model_month": self.model_month,
            "alert": self.alert,
        }
        with open(path, "a") as fh:
            fh.writelines(f"{k}={v}\n" for k, v in fields.items())


def record_run(paths: Paths, result: RunResult) -> Path:
    result.finished = result.finished or now_et()
    row = pd.DataFrame([result.row()], columns=RUN_COLUMNS)
    if paths.runs.exists():
        row = pd.concat([pd.read_csv(paths.runs, dtype=str), row.astype(str)], ignore_index=True)
    return _write_csv(row, paths.runs)


# -- the bids job ------------------------------------------------------------------------------
def _interval_starts(day: date) -> dict[int, pd.Timestamp]:
    """Hour-beginning timestamps of the operating day keyed by local hour (first of a repeated hour)."""
    out: dict[int, pd.Timestamp] = {}
    for ts in clock.operating_day_hours(day):
        out.setdefault(int(ts.hour), ts)
    return out


def forecast_sheet(pred: pd.DataFrame, day: date) -> pd.DataFrame:
    """The quantiles behind a day's sheet: zone, hour, interval_start, lf, own_lf, q05..q95."""
    f = pred.copy()
    starts = _interval_starts(day)
    f["interval_start"] = f["hour"].map(lambda h: starts.get(int(h), pd.NaT))
    for c in FORECAST_COLUMNS:
        if c not in f.columns:
            f[c] = np.nan
    f = f[FORECAST_COLUMNS].copy()
    for c in ["lf", "own_lf"] + Q_COLUMNS:
        f[c] = f[c].astype(float).round(3)
    return f.sort_values(["zone", "hour"], ignore_index=True)


def run_bids(
    day: date | str | None = None,
    root: Path = PROJECT_ROOT,
    config: LiveConfig | None = None,
    force: bool = False,
    store_path: Path | None = None,
    models_dir: Path | None = None,
    log=None,
) -> RunResult:
    """The 03:30 job: feeds, panel, model, ladder, sheet. Returns the run record (also appended)."""
    from nyiso_desk.live.feeds import LiveStore
    from nyiso_desk.live.models import load_model, missing_features
    from nyiso_desk.model.features import build_panel

    log = log or (lambda *_: None)
    cfg = config or load_live_config()
    started = now_et()
    day = clock.parse_day(day) if day else operating_day_for(started)
    paths = Paths(root)
    if paths.bids(day).exists() and not force:
        return RunResult("bids", day, "skip", f"sheet for {day} already exists", started)
    if not force and not in_window(started, cfg.bids_window):
        return RunResult(
            "bids",
            day,
            "skip",
            f"{started:%H:%M} ET is outside the bidding window {cfg.bids_window[0]}-{cfg.bids_window[1]}",
            started,
        )
    settings = load_settings()
    store_path = Path(store_path or PROJECT_ROOT / cfg.store_path)
    models_dir = Path(models_dir or PROJECT_ROOT / cfg.models_dir)
    log(f"bids for {day}: feeds for the {cfg.window_days}-day window into {store_path}")
    live = LiveStore(store_path, settings, cfg.window_days)
    feeds = live.pull(day, log)
    _write_csv(feeds, paths.feeds(day))
    log("panel for the operating day")
    panel = build_panel(live.store, str(day), str(day + timedelta(days=1)))
    live.store.close()
    model = load_model(models_dir, day)
    model_month = f"{model.month:%Y-%m}"
    stale = model.month < pd.Timestamp(day).normalize().replace(day=1)
    panel = model.with_own_load(panel)
    missing = missing_features(panel, model.features)
    required = [f for f in cfg.required_features if f in missing]
    feeds_ok = int((feeds["status"] == "ok").sum())
    notes = [f"model {model_month}" + (" (stale, refit due)" if stale else "")]
    notes.append(f"feeds ok {feeds_ok}/{len(feeds)}")
    if missing:
        shown = ", ".join(missing[:6]) + (", ..." if len(missing) > 6 else "")
        notes.append(f"{len(missing)} features missing ({shown})")
    if required:
        sheet = pd.DataFrame(columns=BID_COLUMNS)
        status = "stand_down"
        notes.insert(0, f"stand-down: required features missing {required}")
    else:
        pred = model.predict(panel)
        ladder = load_ladder()
        bids = build_bids(pred, ladder)
        sheet = bid_file(bids, day)
        _write_csv(forecast_sheet(pred, day), paths.forecasts(day))
        status = "ok"
        notes.insert(
            0,
            f"{len(sheet)} steps, {sheet.loc[sheet['side'] == 'VS', 'mw'].sum():,.0f} MW supply "
            f"and {sheet.loc[sheet['side'] == 'VL', 'mw'].sum():,.0f} MW load summed over hours",
        )
    _write_csv(sheet, paths.bids(day))
    finished = now_et()
    close = clock.da_close(day)
    before_close = bool(finished <= close)
    if status == "ok" and not before_close:
        status = "late"
        notes.insert(0, f"finished {finished:%H:%M} ET, after the {close:%H:%M} close")
    result = RunResult(
        "bids",
        day,
        status,
        "; ".join(notes),
        started,
        finished,
        model_month=model_month,
        n_bids=len(sheet),
        before_close=before_close,
    )
    if status in ("late", "stand_down"):
        result.alert = f"Live desk: bids for {day} {status.replace('_', ' ')}"
    elif stale:
        result.alert = f"Live desk: refit due, no model for {pd.Timestamp(day):%Y-%m}"
    record_run(paths, result)
    log(f"{status}: {result.detail}")
    return result


# -- market data for the results job ----------------------------------------------------------
class MarketData:
    """Single-day pulls straight from NYISO through gridstatus; nothing is stored."""

    def __init__(self, settings=None) -> None:
        from nyiso_desk.ingest.nyiso import NYISOIngestor
        from nyiso_desk.store import Store

        self.settings = settings or load_settings()
        self.ing = NYISOIngestor(Store(":memory:"), self.settings)

    @staticmethod
    def _complete(df: pd.DataFrame, day: date, settings) -> bool:
        hours = {int(ts.hour) for ts in clock.operating_day_hours(day)}
        zones = {n.name.upper() for n in settings.nodes}
        if set(df["zone"].unique()) != zones:
            return False
        return bool((df.groupby("zone")["hour"].nunique() >= len(hours)).all())

    def _lmp(self, day: date, market, value: str) -> pd.DataFrame | None:
        from nyiso_desk.model.features import local_keys

        try:
            raw = self.ing.client.get_lmp(date=str(day), market=market, location_type="zone")
        except Exception:  # noqa: BLE001 - not posted yet, or NYISO unreachable
            return None
        if raw is None or raw.empty:
            return None
        df = self.ing._lmp_frame(raw, lambda iv: iv)
        df = local_keys(
            df[["interval_start", "node_name", "lmp"]].rename(columns={"node_name": "zone"})
        )
        df = df[df["day"] == pd.Timestamp(day)]
        out = (
            df.groupby(["zone", "hour"], as_index=False)["lmp"]
            .mean()
            .rename(columns={"lmp": value})
        )
        out["hour"] = out["hour"].astype(int)
        return out if self._complete(out, day, self.settings) else None

    def da_prices(self, day: date) -> pd.DataFrame | None:
        from gridstatus import Markets

        return self._lmp(day, Markets.DAY_AHEAD_HOURLY, "da")

    def rt_hourly(self, day: date) -> pd.DataFrame | None:
        from gridstatus import Markets

        return self._lmp(day, Markets.REAL_TIME_HOURLY, "rt")

    def scheduled_virtuals(self, day: date) -> pd.DataFrame | None:
        """P-59: the virtual supply and load MW the market scheduled, by zone and hour."""
        from nyiso_desk.ingest.nyiso_reports import ReportsIngestor, fetch_month
        from nyiso_desk.model.features import local_keys
        from nyiso_desk.store import Store

        try:
            raw = fetch_month("zonalBidLoad", "zonalBidLoad", pd.Timestamp(day).replace(day=1))
            rep = ReportsIngestor(Store(":memory:"), self.settings, verbose=False)
            df = rep.zonal_bid_load_frame(raw)
        except Exception:  # noqa: BLE001 - optional context
            return None
        df = local_keys(df.rename(columns={"area": "zone"}))
        df = df[df["day"] == pd.Timestamp(day)]
        if df.empty:
            return None
        out = df.groupby(["zone", "hour"], as_index=False).agg(
            market_vs_mw=("virtual_supply_mw", "mean"), market_vl_mw=("virtual_load_mw", "mean")
        )
        out["hour"] = out["hour"].astype(int)
        return out


# -- results and settlement -------------------------------------------------------------------
def clear_sheet(sheet: pd.DataFrame, da: pd.DataFrame, market: pd.DataFrame | None) -> pd.DataFrame:
    """The sheet against the posted DA: cleared flag, MWh, how far in the money, share of the market."""
    r = sheet.merge(da, on=["zone", "hour"], how="left")
    vs = r["side"].eq("VS").to_numpy()
    r["cleared"] = np.where(vs, r["da"] >= r["price"], r["da"] <= r["price"]) & r["da"].notna()
    r["mwh"] = np.where(r["cleared"], r["mw"], 0.0)
    r["in_the_money"] = np.where(vs, r["da"] - r["price"], r["price"] - r["da"])
    if market is not None and not market.empty:
        r = r.merge(market, on=["zone", "hour"], how="left")
    else:
        r["market_vs_mw"] = np.nan
        r["market_vl_mw"] = np.nan
    r["market_mw"] = np.where(vs, r["market_vs_mw"], r["market_vl_mw"])
    r["share_of_market"] = r["mwh"] / pd.Series(r["market_mw"]).where(pd.Series(r["market_mw"]) > 0)
    return r


def _merge_outcome(paths: Paths, day: date, outcome: pd.DataFrame, col: str) -> None:
    """Add the DA or RT column to the day's forecast sheet, so forecasts can be scored later."""
    p = paths.forecasts(day)
    if not p.exists():
        return
    f = pd.read_csv(p).drop(columns=[col], errors="ignore")
    f = f.merge(outcome[["zone", "hour", col]], on=["zone", "hour"], how="left")
    _write_csv(f, p)


def write_results(paths: Paths, day: date, da: pd.DataFrame, market: pd.DataFrame | None) -> Path:
    sheet = pd.read_csv(paths.bids(day))
    if sheet.empty:
        sheet = pd.DataFrame(columns=BID_COLUMNS)
    r = clear_sheet(sheet, da, market)
    _merge_outcome(paths, day, da, "da")
    return _write_csv(r, paths.results(day))


SETTLED_COLUMNS = [
    "zone",
    "hour",
    "side",
    "level",
    "price",
    "mw",
    "da",
    "rt",
    "cleared",
    "mwh",
    "in_the_money",
    "market_mw",
    "share_of_market",
    "dart",
    "pnl_gross",
    "charges",
    "pnl",
    "charges_ladder",
    "pnl_ladder",
    "q05",
    "q50",
    "q95",
    "tail",
    "outcome",
    "block",
]


def write_settled(paths: Paths, day: date, rt: pd.DataFrame, charge: float) -> Path:
    """Settle a day's results on the hourly RT at `charge`, and at the ladder's own charge."""
    from nyiso_desk.sim.backtest import settle_bids

    r = pd.read_csv(paths.results(day))
    s = r.drop(columns=["cleared", "mwh"], errors="ignore").merge(
        rt, on=["zone", "hour"], how="left"
    )
    fp = paths.forecasts(day)
    if fp.exists():
        f = pd.read_csv(fp)[["zone", "hour", "q05", "q50", "q95"]]
        s = s.merge(f, on=["zone", "hour"], how="left")
    for c in ("q05", "q50", "q95", "market_mw", "share_of_market", "in_the_money"):
        if c not in s.columns:
            s[c] = np.nan
    s["day"] = pd.Timestamp(day)
    if s.empty:
        settled = pd.DataFrame(columns=SETTLED_COLUMNS)
    else:
        settled = settle_bids(s, charge)
        ladder_charge = load_ladder().charge
        settled["charges_ladder"] = settled["mwh"] * ladder_charge
        settled["pnl_ladder"] = settled["pnl_gross"] - settled["charges_ladder"]
        settled["zone"] = settled["zone"].astype(str)
        settled = settled[SETTLED_COLUMNS]
    _merge_outcome(paths, day, rt, "rt")
    return _write_csv(settled, paths.settled(day))


def run_results(
    day: date | str | None = None,
    root: Path = PROJECT_ROOT,
    config: LiveConfig | None = None,
    force: bool = False,
    market: MarketData | None = None,
    today: date | None = None,
    log=None,
) -> RunResult:
    """The 11:30 job: DA results for `day`, settlement of every complete earlier day, dashboard.

    `today` is the Eastern calendar date (defaults to the clock); days before it have complete RT.
    """
    from nyiso_desk.live.dashboard import build_dashboard

    log = log or (lambda *_: None)
    cfg = config or load_live_config()
    started = now_et()
    day = clock.parse_day(day) if day else operating_day_for(started)
    paths = Paths(root)
    if not force and not in_window(started, cfg.results_window):
        return RunResult(
            "results",
            day,
            "skip",
            f"{started:%H:%M} ET is outside the results window {cfg.results_window[0]}-{cfg.results_window[1]}",
            started,
        )
    market = market or MarketData()
    today = today or started.tz_convert(TZ).date()
    done: list[str] = []
    pending: list[str] = []
    for d in paths.sheet_days():
        if d > day or d < day - timedelta(days=LOOKBACK_DAYS) or paths.results(d).exists():
            continue
        da = market.da_prices(d)
        if da is None:
            pending.append(f"DA for {d} not posted")
            continue
        write_results(paths, d, da, market.scheduled_virtuals(d))
        done.append(f"results {d}")
        log(f"results for {d} recorded")
    for d in paths.results_days():
        if d >= today or d < today - timedelta(days=LOOKBACK_DAYS) or paths.settled(d).exists():
            continue
        rt = market.rt_hourly(d)
        if rt is None:
            pending.append(f"RT for {d} incomplete")
            continue
        write_settled(paths, d, rt, cfg.settlement_charge)
        done.append(f"settled {d}")
        log(f"{d} settled")
    build_dashboard(paths, cfg)
    if paths.results(day).exists():
        status = "ok"
    elif paths.bids(day).exists():
        status = "waiting"
    else:
        status = "skip"
        pending.append(f"no sheet for {day}")
    detail = "; ".join(done + pending) or "nothing to do"
    result = RunResult("results", day, status, detail, started, now_et())
    record_run(paths, result)
    log(f"{status}: {detail}")
    return result
