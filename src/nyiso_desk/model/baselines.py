"""Baselines for the hourly RT LBMP: a point from the recent past, plus the empirical quantiles
of that point's own trailing errors.

Every baseline is honest at the close C(D): the points are panel columns (rt_lag2 is the last
complete RT day, rt_lag7 the same hour last week, rt_mean28 the trailing same-hour mean,
da_lag1 yesterday's DA price) and the error window ends on D-2, the last day whose RT and whose
point were both known before C(D).
"""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

QUANTILES: tuple[float, ...] = (0.05, 0.10, 0.25, 0.40, 0.50, 0.60, 0.75, 0.90, 0.95)
BASELINES: dict[str, str] = {
    "persistence": "rt_lag2",
    "last_week": "rt_lag7",
    "seasonal": "rt_mean28",
    "da_lag1": "da_lag1",
}
RESIDUAL_WINDOW = 56  # days of same-block errors behind each quantile
BLOCK_EDGES = ((0, 5, "night"), (6, 12, "morning"), (13, 19, "afternoon"), (20, 23, "evening"))


def qcol(q: float) -> str:
    return f"q{round(q * 100):02d}"


def hour_block(hour: pd.Series) -> pd.Series:
    out = pd.Series("night", index=hour.index, dtype=object)
    for lo, hi, name in BLOCK_EDGES:
        out[(hour >= lo) & (hour <= hi)] = name
    return out


def trailing_quantiles(
    e: np.ndarray, window: int, quantiles, end_lag: int = 2, min_share: float = 0.5
) -> np.ndarray:
    """Quantiles of `e` over the days [i - end_lag - window + 1, i - end_lag] for every day i.

    `e` has one row per consecutive day and one column per hour of the block; NaNs are skipped.
    Rows without `window` prior days, or with too few finite values, are NaN.
    """
    qs = np.asarray(quantiles, dtype=float)
    n = e.shape[0]
    out = np.full((n, len(qs)), np.nan)
    if n < window + end_lag:
        return out
    win = sliding_window_view(e, window, axis=0)  # (n - window + 1, hours, window)
    flat = win.reshape(win.shape[0], -1)
    enough = np.isfinite(flat).sum(axis=1) >= min_share * flat.shape[1]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        q = np.nanquantile(flat, qs, axis=1).T
    q[~enough] = np.nan
    # a window starting at j ends at day j + window - 1 = i - end_lag
    out[window + end_lag - 1 :, :] = q[: n - window - end_lag + 1]
    return out


def baseline_quantiles(
    panel: pd.DataFrame,
    name: str,
    window: int = RESIDUAL_WINDOW,
    quantiles=QUANTILES,
) -> pd.DataFrame:
    """Point + trailing residual quantiles by zone and hour block. Returns keys, rt, da, q cols."""
    point_col = BASELINES[name]
    df = panel[["zone", "day", "hour", "interval_start", "rt", "da", point_col]].copy()
    df["block"] = hour_block(df["hour"])
    df["e"] = df["rt"] - df[point_col]
    days = pd.date_range(df["day"].min(), df["day"].max(), freq="D")
    qnames = [qcol(q) for q in quantiles]
    parts = []
    for (zone, block), g in df.groupby(["zone", "block"], sort=False):
        hours = sorted(g["hour"].unique())
        e = (
            g.pivot_table(index="day", columns="hour", values="e", aggfunc="mean")
            .reindex(index=days, columns=hours)
            .to_numpy()
        )
        rq = trailing_quantiles(e, window, quantiles)
        resid = pd.DataFrame(rq, index=days, columns=qnames).reset_index(names="day")
        m = g.merge(resid, on="day", how="left")
        for c in qnames:
            m[c] = m[point_col] + m[c]
        parts.append(m)
    out = pd.concat(parts, ignore_index=True)
    out = out.sort_values(["day", "hour", "zone"]).reset_index(drop=True)
    return out[["zone", "day", "hour", "interval_start", "rt", "da"] + qnames]
