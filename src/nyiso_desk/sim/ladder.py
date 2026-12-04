"""Quantiles to bids: a stepped virtual supply curve and a stepped virtual load curve per zone-hour.

Every number in `Ladder` was fixed before the first backtest ran and none was changed after it,
which is the plan's rule for Week 7 (zero parameters tuned on the test window). Week 8 varies
them in the open.

A supply step at level a offers `mw` MW at price q_a + charge + margin, where q_a is the
forecast's a-quantile of the real-time price. It clears when the day-ahead LBMP is at or above
the offer. If the forecast is calibrated, real time ends below the offer with probability at
least a, and the cleared MWh earn DA - RT - charge each. A load step at level a bids at
q_a - charge - margin, clears when the DA LBMP is at or below it, and earns RT - DA - charge.
With supply levels above one half and load levels below it, at most one side can clear in a
zone-hour.

Sizing is by conditional value at risk. MW = min(cap, budget / CVaR), where CVaR is the
forecast's expected loss per MWh in its worst 5%, evaluated at the offer price (the clearing
price can only be better):

    supply:  E[RT | RT >= q95] - q_a        load:  q_a - E[RT | RT <= q05]

The conditional mean beyond the outermost quantile is extrapolated with an exponential tail
fitted to the last gap: E[RT | RT > q95] = q95 + (q95 - q90) / ln 2, because an exponential's
mean excess equals its scale and its q95 - q90 gap equals scale * ln 2. The same below q05.
Steps that size below the floor are not placed. The tails of model version 1 are known to be
thin (the 90% band holds 82% of outcomes), so this CVaR understates the risk by a fifth or so;
Week 8 measures by how much.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from nyiso_desk.model.baselines import qcol

LN2 = math.log(2.0)
BID_COLUMNS = ["zone", "hour", "side", "level", "price", "mw"]


@dataclass(frozen=True)
class Ladder:
    supply_levels: tuple[float, ...] = (0.60, 0.75, 0.90)
    load_levels: tuple[float, ...] = (0.40, 0.25, 0.10)
    charge: float = 0.50  # $/MWh haircut on every cleared MWh, built into the offer
    margin: float = 0.0  # $/MWh required beyond the quantile and the charge
    budget: float = 250.0  # $ of CVaR(95%) per step and zone-hour
    mw_cap: float = 5.0  # MW per step
    mw_floor: float = 1.0  # smaller steps are not placed
    mw_step: float = 0.1  # MW granularity

    def to_dict(self) -> dict:
        return asdict(self)


def tail_mean_upper(q90: pd.Series, q95: pd.Series) -> pd.Series:
    """E[RT | RT >= q95] under an exponential tail fitted to the q90-q95 gap."""
    return q95 + (q95 - q90) / LN2


def tail_mean_lower(q05: pd.Series, q10: pd.Series) -> pd.Series:
    """E[RT | RT <= q05] under an exponential tail fitted to the q05-q10 gap."""
    return q05 - (q10 - q05) / LN2


def size(cvar_mwh: pd.Series | np.ndarray, ladder: Ladder) -> np.ndarray:
    """MW per step from the CVaR budget: capped, rounded down to the step, zero under the floor."""
    cvar = np.maximum(np.asarray(cvar_mwh, dtype=float), 1e-9)
    mw = np.minimum(ladder.mw_cap, ladder.budget / cvar)
    mw = np.floor(mw / ladder.mw_step + 1e-9) * ladder.mw_step
    return np.where(mw < ladder.mw_floor, 0.0, mw)


def build_bids(pred: pd.DataFrame, ladder: Ladder = Ladder()) -> pd.DataFrame:
    """One row per zone-hour-step: side, level, price, mw, the sizing CVaR; outcomes carried along.

    `pred` is the walk-forward quantile frame (zone, day, hour, q05..q95, and if present
    interval_start, da, rt). Rows with a missing quantile are skipped; steps that size to zero
    are not placed.
    """
    needed = [qcol(q) for q in (0.05, 0.10, 0.90, 0.95)]
    needed += [qcol(q) for q in ladder.supply_levels + ladder.load_levels]
    missing = sorted(set(needed) - set(pred.columns))
    if missing:
        raise KeyError(f"quantile columns missing from predictions: {missing}")
    base = pred.dropna(subset=sorted(set(needed))).reset_index(drop=True)
    carry = [
        c
        for c in ["zone", "day", "hour", "interval_start", "da", "rt", "q05", "q50", "q95"]
        if c in base.columns
    ]
    upper = tail_mean_upper(base["q90"], base["q95"])
    lower = tail_mean_lower(base["q05"], base["q10"])
    frames = []
    for level in ladder.supply_levels:
        q = base[qcol(level)]
        f = base[carry].copy()
        f["side"] = "VS"
        f["level"] = level
        f["price"] = q + ladder.charge + ladder.margin
        f["cvar_mwh"] = upper - q
        f["mw"] = size(f["cvar_mwh"], ladder)
        frames.append(f)
    for level in ladder.load_levels:
        q = base[qcol(level)]
        f = base[carry].copy()
        f["side"] = "VL"
        f["level"] = level
        f["price"] = q - ladder.charge - ladder.margin
        f["cvar_mwh"] = q - lower
        f["mw"] = size(f["cvar_mwh"], ladder)
        frames.append(f)
    bids = pd.concat(frames, ignore_index=True)
    bids = bids[bids["mw"] > 0]
    order = [c for c in ["day", "zone", "hour", "side", "level"] if c in bids.columns]
    return bids.sort_values(order, ignore_index=True)


def load_ladder(config_path: Path | None = None) -> Ladder:
    """The frozen live ladder from the `ladder:` block of desk.yaml (Week 8).

    Keys absent from the block keep the Week 7 defaults; lists become tuples.
    """
    from nyiso_desk.config import DEFAULT_CONFIG, _read_yaml

    cfg = _read_yaml(config_path or DEFAULT_CONFIG).get("ladder") or {}
    fields = Ladder.__dataclass_fields__
    unknown = sorted(set(cfg) - set(fields))
    if unknown:
        raise KeyError(f"unknown ladder keys in desk.yaml: {unknown}")
    kw = {k: tuple(v) if isinstance(v, list) else v for k, v in cfg.items()}
    return Ladder(**kw)  # type: ignore[arg-type]


def bid_file(bids: pd.DataFrame, day) -> pd.DataFrame:
    """The bid sheet for one operating day in the format the live desk will commit (Week 9)."""
    d = pd.Timestamp(day).date()
    rows = bids[pd.to_datetime(bids["day"]).dt.date == d]
    out = rows[BID_COLUMNS].copy()
    out["price"] = out["price"].round(2)
    out["mw"] = out["mw"].round(1)
    return out.sort_values(["zone", "hour", "side", "level"], ignore_index=True)
