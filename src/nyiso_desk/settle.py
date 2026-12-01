"""Virtual transaction mechanics: clearing and settlement.

INC: an offer to sell in the day-ahead market with no generator behind it. Clears when the DA
LMP is at or above the offer price. Settles by buying back at real time:
    P&L per MWh = DA - RT - uplift.
DEC: a bid to buy in the day-ahead market with no load behind it. Clears when the DA LMP is at
or below the bid price. Settles by selling at real time:
    P&L per MWh = RT - DA - uplift.
RT is the simple average of the twelve 5-minute LMPs in the hour (PJM settles each interval;
for a flat hourly MW position the hourly mean is exact).
"""

from __future__ import annotations

from typing import Literal

import pandas as pd

Side = Literal["INC", "DEC"]


def clears(side: Side, price: float, da_lmp: float) -> bool:
    if side == "INC":
        return da_lmp >= price
    if side == "DEC":
        return da_lmp <= price
    raise ValueError(side)


def pnl_per_mwh(side: Side, da_lmp: float, rt_lmp: float, uplift_per_mwh: float = 0.0) -> float:
    if side == "INC":
        return da_lmp - rt_lmp - uplift_per_mwh
    if side == "DEC":
        return rt_lmp - da_lmp - uplift_per_mwh
    raise ValueError(side)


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
