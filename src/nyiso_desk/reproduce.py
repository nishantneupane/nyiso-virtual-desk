"""`desk reproduce`: a fresh clone to a backtest on recent months in under half an hour (Week 11).

The desk proper rests on a store backfilled from 2021 (2.4 GB, an afternoon of pulls) and a
monthly walk-forward over fifty-nine test months (about eighty minutes of fitting). This module
runs the same code on a short window so that a stranger can watch the pipeline work end to end:

1. pull the hourly feeds for the last `months` complete months into the store (the Week 2
   backfill without the 5-minute tables, `ingest/backfill.py`);
2. build the point-in-time panel under the 05:00 ET cutoff rules (`model/features.py`);
3. fit the own-load model and the quantile price model for each of the last `test_months`
   months on the rows before it (`model/lgbm.py`, the fixed parameters);
4. price the frozen ladder from desk.yaml, clear it against the day-ahead price and settle it
   on the hourly real-time price (`sim/ladder.py`, `sim/backtest.py`);
5. print the result beside the full run's figures for the same months.

Nothing is tuned and nothing is skipped. The one difference from the full run is history: each
month's model here sees under a year of rows instead of up to five years, so the quantiles, and
with them the bids, differ. The reference table, `notes/figures/W11-reference.csv`, is the full
run's walk-forward predictions priced with the same ladder (`desk reproduce --write-reference`),
so the comparison isolates that one difference.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from nyiso_desk.config import Settings
from nyiso_desk.store import Store

REFERENCE = Path("notes/figures/W11-reference.csv")
OUT_DIR = Path("data/reproduce")
MONTHS = 12
TEST_MONTHS = 3


@dataclass(frozen=True)
class Window:
    """Complete months only: `end` is the first day of the month `today` falls in."""

    start: pd.Timestamp
    end: pd.Timestamp
    first_test: pd.Timestamp
    last_test: pd.Timestamp

    @property
    def test_months(self) -> list[pd.Timestamp]:
        return list(pd.date_range(self.first_test, self.last_test, freq="MS"))

    @property
    def training_months(self) -> int:
        """Months of history the first test month's model sees."""
        return (
            (self.first_test.year - self.start.year) * 12 + self.first_test.month - self.start.month
        )

    def dates(self) -> tuple[str, str]:
        return f"{self.start:%Y-%m-%d}", f"{self.end:%Y-%m-%d}"


def window(today, months: int = MONTHS, test_months: int = TEST_MONTHS) -> Window:
    """The last `months` complete months, the last `test_months` of them held out in turn."""
    if months < 2 or test_months < 1:
        raise ValueError("months must be at least 2 and test_months at least 1")
    end = pd.Timestamp(today).normalize().replace(day=1)
    start = end - pd.DateOffset(months=months)
    first_test = end - pd.DateOffset(months=test_months)
    last_test = end - pd.DateOffset(months=1)
    if first_test <= start:
        raise ValueError("test_months must leave at least one month of history before the first")
    return Window(start, end, first_test, last_test)


def read_reference(path: Path = REFERENCE) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame(columns=["month", "mwh", "pnl", "pnl_per_mwh", "hit_rate"])
    ref = pd.read_csv(path)
    ref["month"] = pd.to_datetime(ref["month"])
    return ref


def compare(by_month: pd.DataFrame, reference: pd.DataFrame) -> pd.DataFrame:
    """This run against the full run, month by month, with a total row."""
    cols = ["month", "mwh", "pnl", "pnl_per_mwh", "hit_rate"]
    short = by_month[cols].copy()
    short["month"] = pd.to_datetime(short["month"])
    ref = reference[cols].copy() if not reference.empty else reference
    out = short.merge(ref, on="month", how="left", suffixes=("", "_full"))
    for c in ("mwh_full", "pnl_full", "pnl_per_mwh_full", "hit_rate_full"):
        if c not in out.columns:
            out[c] = float("nan")
    total = {
        "month": pd.NaT,
        "mwh": out["mwh"].sum(),
        "pnl": out["pnl"].sum(),
        "pnl_per_mwh": out["pnl"].sum() / out["mwh"].sum() if out["mwh"].sum() else float("nan"),
        "hit_rate": float("nan"),
        "mwh_full": out["mwh_full"].sum(),
        "pnl_full": out["pnl_full"].sum(),
        "pnl_per_mwh_full": (
            out["pnl_full"].sum() / out["mwh_full"].sum() if out["mwh_full"].sum() else float("nan")
        ),
        "hit_rate_full": float("nan"),
    }
    out = pd.concat([out, pd.DataFrame([total])], ignore_index=True)
    out["label"] = [f"{m:%b %Y}" if pd.notna(m) else "total" for m in out["month"]]
    return out[["label", *[c for c in out.columns if c not in ("label", "month")]]]


def write_reference(price_dir: Path, path: Path = REFERENCE, ladder=None) -> pd.DataFrame:
    """The full run's monthly table with the frozen ladder, for `compare` to read."""
    from nyiso_desk.model.lgbm import read_predictions
    from nyiso_desk.sim.backtest import attribution, settle_bids
    from nyiso_desk.sim.ladder import build_bids, load_ladder

    ladder = ladder or load_ladder()
    pred = read_predictions(price_dir)
    if pred.empty:
        raise FileNotFoundError(f"no walk-forward predictions in {price_dir}")
    pred["day"] = pd.to_datetime(pred["day"])
    settled = settle_bids(build_bids(pred, ladder), ladder.charge)
    table = attribution(settled, ["month"])[["month", "n", "mwh", "pnl", "pnl_per_mwh", "hit_rate"]]
    table["month"] = pd.to_datetime(table["month"]).dt.strftime("%Y-%m-%d")
    path.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(path, index=False)
    return table


class _Lap:
    def __init__(self) -> None:
        self.t0 = time.monotonic()
        self.last = self.t0

    def lap(self) -> float:
        now = time.monotonic()
        secs, self.last = now - self.last, now
        return secs

    def total(self) -> float:
        return time.monotonic() - self.t0


def run(
    store: Store,
    settings: Settings,
    w: Window,
    out_dir: Path = OUT_DIR,
    reference: Path = REFERENCE,
    ladder=None,
    log: Callable[[str], None] = print,
) -> dict:
    """The five stages, timed. Returns metrics, the monthly table, the comparison and timings."""
    from nyiso_desk.ingest import backfill
    from nyiso_desk.model.features import LOAD_MODEL_FEATURES, build_panel, feature_columns
    from nyiso_desk.model.lgbm import (
        LOAD_PARAMS,
        LOAD_ROUNDS,
        PRICE_PARAMS,
        PRICE_ROUNDS,
        walk_forward,
        with_own_load,
    )
    from nyiso_desk.sim.backtest import attribution, daily_pnl, metrics, settle_bids
    from nyiso_desk.sim.ladder import build_bids, load_ladder

    start, end = w.dates()
    first, last = f"{w.first_test:%Y-%m-%d}", f"{w.last_test:%Y-%m-%d}"
    out_dir.mkdir(parents=True, exist_ok=True)
    timings: dict[str, float] = {}
    lap = _Lap()

    log(f"[1/5] feeds {start} to {end} into {settings.db_path}")
    rows = backfill.run(store, settings, start, end, rt5=False, verbose=False, log=log)
    timings["feeds"] = lap.lap()

    log("[2/5] the point-in-time panel")
    panel = build_panel(store, start, end, log=log)
    panel.to_parquet(out_dir / "panel.parquet", index=False)
    log(f"panel {panel.shape[0]:,} rows x {len(feature_columns(panel))} features")
    timings["panel"] = lap.lap()

    log(f"[3/5] own load model, {first[:7]} to {last[:7]}")
    walk_forward(
        panel,
        LOAD_MODEL_FEATURES,
        "load_act",
        out_dir / "load",
        LOAD_PARAMS,
        LOAD_ROUNDS,
        quantiles=None,
        first_test=first,
        last_test=last,
        train_start=start,
        carry=("lf",),
        resume=False,
        log=log,
    )
    timings["load model"] = lap.lap()

    log(f"[4/5] quantile price model, {first[:7]} to {last[:7]}")
    with_load = with_own_load(panel, out_dir / "load")
    pred = walk_forward(
        with_load,
        feature_columns(with_load),
        "rt",
        out_dir / "price",
        PRICE_PARAMS,
        PRICE_ROUNDS,
        first_test=first,
        last_test=last,
        train_start=start,
        resume=False,
        log=log,
    )
    timings["price model"] = lap.lap()

    log("[5/5] the frozen ladder, cleared against DA and settled on RT")
    ladder = ladder or load_ladder()
    pred["day"] = pd.to_datetime(pred["day"])
    settled = settle_bids(build_bids(pred, ladder), ladder.charge)
    daily = daily_pnl(settled)
    m = metrics(daily, settled)
    by_month = attribution(settled, ["month"])
    settled.to_parquet(out_dir / "settled.parquet", index=False)
    daily.to_csv(out_dir / "daily.csv", index=False)
    by_month.to_csv(out_dir / "by-month.csv", index=False)
    table = compare(by_month, read_reference(reference))
    table.to_csv(out_dir / "comparison.csv", index=False)
    timings["ladder"] = lap.lap()
    timings["total"] = lap.total()
    return {
        "window": w,
        "rows": rows,
        "metrics": m,
        "by_month": by_month,
        "comparison": table,
        "timings": timings,
        "ladder": ladder.to_dict(),
    }
