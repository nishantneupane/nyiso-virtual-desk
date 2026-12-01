"""Virtual transaction mechanics: clearing and settlement, one transaction at a time.

Virtual supply (NYISO's name; PJM calls it an INC): an offer to sell in the day-ahead market
with no generator behind it. Clears when the DA LBMP is at or above the offer price. Settles by
buying back at real time:
    P&L per MWh = DA - RT - charges.
Virtual load (a DEC): a bid to buy in the day-ahead market with no load behind it. Clears when
the DA LBMP is at or below the bid price. Settles by selling at real time:
    P&L per MWh = RT - DA - charges.
NYISO settles on the zonal RT LBMP integrated over the hour, which is what its hourly file
carries. `hourly_integrated_from_5min` rebuilds it from posted 5-minute prices by duration,
because RTD's grid is irregular (some hours post 13 or 14 intervals); the simple mean in
`hourly_mean_from_5min` is kept for a flat 12-interval hour.

The vectorised version of the same rules for a whole backtest is `sim.backtest.settle_bids`.
"""

from __future__ import annotations

from typing import Literal

import pandas as pd

Side = Literal["INC", "DEC", "VS", "VL"]
SIDE_ALIAS = {"INC": "INC", "VS": "INC", "DEC": "DEC", "VL": "DEC"}


def _side(side: str) -> str:
    try:
        return SIDE_ALIAS[side]
    except KeyError:
        raise ValueError(side) from None


def clears(side: Side, price: float, da_lmp: float) -> bool:
    if _side(side) == "INC":
        return da_lmp >= price
    return da_lmp <= price


def pnl_per_mwh(side: Side, da_lmp: float, rt_lmp: float, uplift_per_mwh: float = 0.0) -> float:
    if _side(side) == "INC":
        return da_lmp - rt_lmp - uplift_per_mwh
    return rt_lmp - da_lmp - uplift_per_mwh


def settle(
    side: Side, mw: float, price: float, da_lmp: float, rt_lmp: float, uplift_per_mwh: float = 0.0
) -> dict:
    """Settle one hourly virtual transaction. Returns cleared flag, MWh and dollar P&L."""
    did_clear = clears(side, price, da_lmp)
    mwh = mw if did_clear else 0.0
    pnl = mwh * pnl_per_mwh(side, da_lmp, rt_lmp, uplift_per_mwh) if did_clear else 0.0
    return {"cleared": did_clear, "mwh": mwh, "pnl": pnl}


def hourly_mean_from_5min(rt5: pd.DataFrame) -> pd.DataFrame:
    """Collapse 5-minute RT LMPs to hourly means. Expects interval_start (tz-aware), node_id, lmp."""
    df = rt5.copy()
    df["interval_start"] = df["interval_start"].dt.floor("h")
    out = df.groupby(["interval_start", "node_id"], as_index=False).agg(
        rt_lmp=("lmp", "mean"), n_rt_intervals=("lmp", "size")
    )
    return out


def hourly_integrated_from_5min(rt5: pd.DataFrame) -> pd.DataFrame:
    """Duration-weighted hourly mean: each posted interval counts until the next one or the hour end.

    Expects interval_start (tz-aware), node_id, lmp. The last interval of an hour runs to the
    end of the hour; an interval that starts off the five-minute grid shortens the one before it.
    """
    df = rt5.sort_values(["node_id", "interval_start"]).copy()
    hour = df["interval_start"].dt.floor("h")
    end = hour + pd.Timedelta(hours=1)
    nxt = df.groupby("node_id")["interval_start"].shift(-1).fillna(end)
    stop = nxt.where(nxt < end, end)
    df["w"] = (stop - df["interval_start"]).dt.total_seconds().clip(lower=0.0)
    df["lw"] = df["lmp"] * df["w"]
    df["interval_start"] = hour
    g = df.groupby(["interval_start", "node_id"], as_index=False).agg(
        lw=("lw", "sum"), w=("w", "sum"), n_rt_intervals=("lmp", "size")
    )
    g["rt_lmp"] = g["lw"] / g["w"]
    return g[["interval_start", "node_id", "rt_lmp", "n_rt_intervals"]]
