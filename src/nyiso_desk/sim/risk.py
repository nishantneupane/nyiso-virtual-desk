"""Week 8: regimes, sensitivities, the tail-risk bound, and a configuration chosen on a declared window.

Everything here re-runs the Week 7 ladder on the walk-forward quantiles and slices or perturbs
the result. Nothing refits a model. The configuration grid is the one place a choice is made,
and it is made on the development window only; the held-out window is reported for every
candidate so the reader can see what the selection bought.
"""

from __future__ import annotations

import itertools
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from nyiso_desk.sim import backtest as B
from nyiso_desk.sim.ladder import Ladder, build_bids

# Champlain Hudson Power Express reached commercial operation in May 2026 (posted limit zero
# through March 2026, a cable fault for about three weeks of July 2026; note W4).
CHPE_START = pd.Timestamp("2026-05-01")
# Winter Storm Elliott.
ELLIOTT = (pd.Timestamp("2022-12-23"), pd.Timestamp("2022-12-26"))
# The configuration is chosen on the first window and reported on the second.
DEV_WINDOW = (pd.Timestamp("2022-01-01"), pd.Timestamp("2023-12-31"))
HOLDOUT_WINDOW = (pd.Timestamp("2024-01-01"), pd.Timestamp("2026-11-30"))

SCORE_KEYS = [
    "days",
    "total_mwh",
    "total_pnl",
    "pnl_per_mwh",
    "sharpe",
    "hit_rate_days",
    "max_drawdown",
    "worst_day_pnl",
    "inside_pnl",
    "tail_pnl",
]


def _days(df: pd.DataFrame) -> pd.Series:
    return pd.to_datetime(df["day"])


def _empty_score() -> dict:
    out = dict.fromkeys(SCORE_KEYS, float("nan"))
    out.update({"days": 0, "total_mwh": 0.0, "total_pnl": 0.0, "inside_pnl": 0.0, "tail_pnl": 0.0})
    return out


def score(
    settled: pd.DataFrame,
    lo: pd.Timestamp | None = None,
    hi: pd.Timestamp | None = None,
    day_filter=None,
) -> dict:
    """Headline scores of a subset of settled steps on its own calendar of days.

    The daily series runs over every calendar day from lo to hi (default: the subset's span),
    kept by `day_filter` if given, with zero on days nothing cleared, so Sharpe ratios of
    different regimes are on the same footing: a winter regime is scored on winter days only.
    """
    s = settled
    d = _days(s)
    if lo is not None:
        s = s[d >= lo]
        d = _days(s)
    if hi is not None:
        s = s[d <= hi]
        d = _days(s)
    if day_filter is not None and len(s):
        s = s[day_filter(pd.DatetimeIndex(d))]
    if s.empty or not s["cleared"].any():
        return _empty_score()
    daily = B.daily_pnl(s)
    idx = pd.date_range(lo or daily["day"].min(), hi or daily["day"].max(), freq="D")
    if day_filter is not None:
        idx = idx[day_filter(idx)]
    daily = daily.set_index("day").reindex(idx).fillna(0.0)
    daily.index.name = "day"
    daily["cum_pnl"] = daily["pnl"].cumsum()
    daily["drawdown"] = daily["cum_pnl"] - daily["cum_pnl"].cummax()
    daily = daily.reset_index()
    m = B.metrics(daily, s)
    trades = s[s["cleared"]]
    out = {k: m[k] for k in SCORE_KEYS if k in m}
    out["tail_pnl"] = float(trades.loc[trades["tail"], "pnl"].sum())
    out["inside_pnl"] = float(trades.loc[~trades["tail"], "pnl"].sum())
    return out


def _months(months: list[int]):
    return lambda idx: idx.month.isin(months)


def regime_table(settled: pd.DataFrame) -> pd.DataFrame:
    """The plan's regime splits: season, with and without Elliott, Zone J before and after CHPE."""
    rows = []

    def add(name, sub, lo=None, hi=None, day_filter=None):
        rows.append({"regime": name, **score(sub, lo, hi, day_filter)})

    d = _days(settled)
    add("all zones, all days", settled)
    add("winter (Dec-Feb)", settled, day_filter=_months([12, 1, 2]))
    add("summer (Jun-Aug)", settled, day_filter=_months([6, 7, 8]))
    add("shoulder (Mar-May, Sep-Nov)", settled, day_filter=_months([3, 4, 5, 9, 10, 11]))
    elliott = (d >= ELLIOTT[0]) & (d <= ELLIOTT[1])
    add("Elliott, 23-26 Dec 2022", settled[elliott])
    not_elliott = lambda idx: ~((idx >= ELLIOTT[0]) & (idx <= ELLIOTT[1]))
    add("all days without Elliott", settled[~elliott], day_filter=not_elliott)
    nyc = settled[settled["zone"] == "N.Y.C."]
    rest = settled[settled["zone"] != "N.Y.C."]
    add("Zone J, Jan 2022 - Apr 2026 (before CHPE)", nyc, hi=CHPE_START - pd.Timedelta(days=1))
    add(
        "Zone J, May 2025 - Apr 2026 (twelve months before CHPE)",
        nyc,
        lo=pd.Timestamp("2025-05-01"),
        hi=CHPE_START - pd.Timedelta(days=1),
    )
    add("Zone J, May - Nov 2026 (after CHPE)", nyc, lo=CHPE_START)
    add(
        "Zone J, Jul 2026 (CHPE cable fault)",
        nyc,
        lo=pd.Timestamp("2026-07-01"),
        hi=pd.Timestamp("2026-07-31"),
    )
    add(
        "Zone J, May - Nov 2025 (same months, year before)",
        nyc,
        lo=pd.Timestamp("2025-05-01"),
        hi=pd.Timestamp("2025-11-30"),
    )
    add("other zones, May - Nov 2026", rest, lo=CHPE_START)
    add(
        "other zones, May - Nov 2025",
        rest,
        lo=pd.Timestamp("2025-05-01"),
        hi=pd.Timestamp("2025-11-30"),
    )
    return pd.DataFrame(rows)


def charge_sensitivity(
    pred: pd.DataFrame,
    base: Ladder | None = None,
    charges: tuple[float, ...] = (0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0),
) -> pd.DataFrame:
    """Re-price the ladder at each charge (the charge sits inside the offer) and re-score."""
    base = base or Ladder()
    rows = []
    for c in charges:
        ladder = replace(base, charge=c)
        settled = B.settle_bids(build_bids(pred, ladder), c)
        rows.append({"charge": c, "clear_rate": float(settled["cleared"].mean()), **score(settled)})
    return pd.DataFrame(rows)


def clearing_sensitivity(
    pred: pd.DataFrame,
    ladder: Ladder | None = None,
    deltas: tuple[float, ...] = (0.0, 1.0, 2.0, 5.0),
    slippages: tuple[float, ...] = (0.0, 0.5, 1.0, 2.0),
) -> pd.DataFrame:
    """Two ways a price taker's clearing assumption can be wrong.

    Marginal steps: a step whose offer sits within $delta of the DA price is the one a small
    price move, or the desk's own MW, would flip; drop those as if they had not cleared.
    Slippage: every cleared step clears at a price worse by $s than the posted DA, which is
    what the desk's own MW do to the price if they are not negligible. A uniform fill fraction
    scales every dollar figure linearly and leaves the ratios alone, so it is not tabulated.
    """
    ladder = ladder or Ladder()
    base = B.settle_bids(build_bids(pred, ladder), ladder.charge)
    rows = []
    for delta in deltas:
        s = base.copy()
        marginal = s["cleared"] & ((s["da"] - s["price"]).abs() < delta)
        s.loc[marginal, "cleared"] = False
        s.loc[marginal, ["mwh", "pnl_gross", "charges", "pnl"]] = 0.0
        rows.append(
            {
                "test": "marginal steps not cleared",
                "value": delta,
                "share_of_cleared_affected": float(marginal.sum() / base["cleared"].sum()),
                **score(s),
            }
        )
    for slip in slippages:
        s = base.copy()
        s["pnl_gross"] = s["pnl_gross"] - s["mwh"] * slip
        s["pnl"] = s["pnl"] - s["mwh"] * slip
        rows.append(
            {
                "test": "clearing price worse by $",
                "value": slip,
                "share_of_cleared_affected": 1.0 if slip else 0.0,
                **score(s),
            }
        )
    return pd.DataFrame(rows)


def tail_bound(settled: pd.DataFrame) -> tuple[pd.Series, pd.DataFrame]:
    """How much of the P&L is selling tail risk, and what the CVaR budget bounds.

    Per day: the budgeted CVaR is the sum over cleared steps of the forecast's CVaR per MWh
    times the MWh, the expected loss if every step landed in its worst 5%. The realised loss
    is compared with it. Per step: the realised loss per MWh in the worst 5% of cleared steps
    against the forecast CVaR those steps carried, which says how far the Week 6 tails are off.
    """
    t = settled[settled["cleared"]].copy()
    t["day"] = pd.to_datetime(t["day"])
    t["budget"] = t["cvar_mwh"] * t["mwh"]
    daily = t.groupby("day").agg(pnl=("pnl", "sum"), mwh=("mwh", "sum"), budget=("budget", "sum"))
    daily = daily.reset_index()
    daily["loss"] = (-daily["pnl"]).clip(lower=0.0)
    daily["ratio"] = np.where(daily["loss"] > 0, daily["loss"] / daily["budget"], np.nan)
    loss_days = daily[daily["loss"] > 0]
    worst = daily.loc[daily["loss"].idxmax()]
    loss_mwh = -t["pnl_gross"] / t["mwh"]
    cut = loss_mwh.quantile(0.95)
    realised_cvar = float(loss_mwh[loss_mwh >= cut].mean())
    total = float(t["pnl"].sum())
    inside = float(t.loc[~t["tail"], "pnl"].sum())
    tail = float(t.loc[t["tail"], "pnl"].sum())
    out = {
        "inside_band_pnl": inside,
        "tail_pnl": tail,
        "net_pnl": total,
        "kept_per_premium_dollar": total / inside if inside else float("nan"),
        "mean_daily_budget": float(daily["budget"].mean()),
        "mean_daily_mwh": float(daily["mwh"].mean()),
        "loss_days": len(loss_days),
        "days_loss_over_budget": int((loss_days["ratio"] > 1).sum()),
        "ratio_median_on_loss_days": float(loss_days["ratio"].median()),
        "ratio_p95_on_loss_days": float(loss_days["ratio"].quantile(0.95)),
        "ratio_max": float(loss_days["ratio"].max()),
        "ratio_max_day": worst["day"],
        "daily_loss_p95": float(daily["loss"].quantile(0.95)),
        "daily_loss_p99": float(daily["loss"].quantile(0.99)),
        "daily_loss_max": float(daily["loss"].max()),
        "forecast_cvar_per_mwh_mean": float(t["cvar_mwh"].mean()),
        "realised_cvar95_per_mwh": realised_cvar,
        "realised_over_forecast_cvar": realised_cvar / float(t["cvar_mwh"].mean()),
    }
    for side in ("VS", "VL"):
        x = t[t["side"] == side]
        if len(x):
            lm = -x["pnl_gross"] / x["mwh"]
            c = lm.quantile(0.95)
            out[f"{side}_forecast_cvar_per_mwh_mean"] = float(x["cvar_mwh"].mean())
            out[f"{side}_realised_cvar95_per_mwh"] = float(lm[lm >= c].mean())
    return pd.Series(out, name="value"), daily


GRID_SIDES = {"both": True, "supply only": False}
GRID_LEVELS = {
    "q60/q75/q90": ((0.60, 0.75, 0.90), (0.40, 0.25, 0.10)),
    "q75/q90": ((0.75, 0.90), (0.25, 0.10)),
    "q90": ((0.90,), (0.10,)),
}
GRID_MARGINS = (0.0, 2.0)
GRID_SIZING = {"$250 budget, 5 MW cap": (250.0, 5.0), "$100 budget, 10 MW cap": (100.0, 10.0)}


def configuration_grid(
    pred: pd.DataFrame,
    dev: tuple[pd.Timestamp, pd.Timestamp] = DEV_WINDOW,
    holdout: tuple[pd.Timestamp, pd.Timestamp] = HOLDOUT_WINDOW,
    charge: float = 0.5,
    min_mwh_per_day: float = 300.0,
) -> pd.DataFrame:
    """Twenty-four candidate ladders, each scored on the development and the held-out window.

    Selection rule, fixed before the grid ran: the highest development-window Sharpe among
    candidates that clear at least `min_mwh_per_day` on that window. The held-out columns are
    reported for every candidate and play no part in the choice.
    """
    rows = []
    for (side_name, both), (lvl_name, (sl, ll)), margin, (
        size_name,
        (budget, cap),
    ) in itertools.product(
        GRID_SIDES.items(), GRID_LEVELS.items(), GRID_MARGINS, GRID_SIZING.items()
    ):
        ladder = Ladder(
            supply_levels=sl,
            load_levels=ll if both else (),
            charge=charge,
            margin=margin,
            budget=budget,
            mw_cap=cap,
        )
        settled = B.settle_bids(build_bids(pred, ladder), charge)
        d = score(settled, *dev)
        h = score(settled, *holdout)
        row = {
            "sides": side_name,
            "levels": lvl_name,
            "margin": margin,
            "sizing": size_name,
            **{f"dev_{k}": v for k, v in d.items()},
            **{f"hold_{k}": v for k, v in h.items()},
        }
        row["dev_mwh_per_day"] = d["total_mwh"] / d["days"] if d["days"] else 0.0
        row["hold_mwh_per_day"] = h["total_mwh"] / h["days"] if h["days"] else 0.0
        row["ladder"] = ladder
        rows.append(row)
    grid = pd.DataFrame(rows)
    eligible = grid["dev_mwh_per_day"] >= min_mwh_per_day
    grid["eligible"] = eligible
    grid["selected"] = False
    if eligible.any():
        best = grid.loc[eligible, "dev_sharpe"].idxmax()
        grid.loc[best, "selected"] = True
    return grid


def selected_ladder(grid: pd.DataFrame) -> Ladder:
    row = grid[grid["selected"]]
    if row.empty:
        raise ValueError("no candidate met the minimum volume on the development window")
    return row.iloc[0]["ladder"]


# -- figures ---------------------------------------------------------------------------------


def make_figures(
    regimes: pd.DataFrame,
    charges: pd.DataFrame,
    tail_daily: pd.DataFrame,
    grid: pd.DataFrame,
    out_dir: Path,
) -> list[Path]:
    plt = B._style()
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []

    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.bar(charges["charge"], charges["pnl_per_mwh"], width=0.15, color="black", label="net $/MWh")
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xlabel("charge, $ per cleared MWh (built into the offer)")
    ax.set_ylabel("net P&L per cleared MWh, $")
    ax2 = ax.twinx()
    ax2.plot(charges["charge"], charges["sharpe"], color="steelblue", marker="o", label="Sharpe")
    ax2.set_ylabel("Sharpe", color="steelblue")
    ax.set_title("Sensitivity to charges")
    fig.tight_layout()
    p = out_dir / "W8-1-charges.png"
    fig.savefig(p)
    plt.close(fig)
    paths.append(p)

    fig, ax = plt.subplots(figsize=(10, 5))
    r = regimes.iloc[::-1]
    colors = ["firebrick" if v < 0 else "steelblue" for v in r["pnl_per_mwh"]]
    ax.barh(r["regime"], r["pnl_per_mwh"], color=colors)
    ax.axvline(0, color="black", lw=0.8)
    ax.set_xlabel("net P&L per cleared MWh, $")
    ax.set_title("Regimes")
    fig.tight_layout()
    p = out_dir / "W8-2-regimes.png"
    fig.savefig(p)
    plt.close(fig)
    paths.append(p)

    fig, ax = plt.subplots(figsize=(7, 5))
    ld = tail_daily[tail_daily["loss"] > 0]
    ax.scatter(ld["budget"] / 1e3, ld["loss"] / 1e3, s=8, color="black", alpha=0.5)
    lim = max(ld["budget"].max(), ld["loss"].max()) / 1e3
    ax.plot([0, lim], [0, lim], color="firebrick", lw=1, label="loss equals budgeted CVaR")
    ax.set_xlabel("budgeted CVaR(95%) of the day's cleared steps, $ thousand")
    ax.set_ylabel("realised daily loss, $ thousand")
    ax.set_title("Loss days against the forecast's own tail budget")
    ax.legend()
    fig.tight_layout()
    p = out_dir / "W8-3-tail-bound.png"
    fig.savefig(p)
    plt.close(fig)
    paths.append(p)

    fig, ax = plt.subplots(figsize=(7, 5))
    g = grid
    ax.scatter(
        g.loc[~g["eligible"], "dev_sharpe"],
        g.loc[~g["eligible"], "hold_sharpe"],
        marker="x",
        color="grey",
        label="below the volume floor",
    )
    ax.scatter(
        g.loc[g["eligible"], "dev_sharpe"],
        g.loc[g["eligible"], "hold_sharpe"],
        color="black",
        label="eligible",
    )
    sel = g[g["selected"]]
    ax.scatter(
        sel["dev_sharpe"],
        sel["hold_sharpe"],
        marker="*",
        s=220,
        color="gold",
        edgecolor="black",
        label="selected on 2022-23",
    )
    base = g[
        (g["sides"] == "both")
        & (g["levels"] == "q60/q75/q90")
        & (g["margin"] == 0.0)
        & (g["sizing"] == "$250 budget, 5 MW cap")
    ]
    ax.scatter(
        base["dev_sharpe"],
        base["hold_sharpe"],
        marker="s",
        s=90,
        facecolor="none",
        edgecolor="steelblue",
        label="Week 7 ladder",
    )
    ax.set_xlabel("Sharpe on the development window, 2022-2023")
    ax.set_ylabel("Sharpe on the held-out window, 2024-Nov 2026")
    ax.set_title("Twenty-four candidate ladders")
    ax.legend(fontsize=8)
    fig.tight_layout()
    p = out_dir / "W8-4-grid.png"
    fig.savefig(p)
    plt.close(fig)
    paths.append(p)

    return paths


def leakage_figure(leakage: pd.DataFrame, out_dir: Path) -> Path:
    """Pinball by test month: the real model, the shuffled-target model and two baselines."""
    plt = B._style()
    out_dir.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(9, 4.2))
    x = np.arange(len(leakage))
    cols = [
        ("pinball_model", "model", "black"),
        ("pinball_shuffled", "shuffled target", "firebrick"),
        ("pinball_seasonal", "seasonal baseline", "forestgreen"),
        ("pinball_da_lag1", "DA lag 1 baseline", "steelblue"),
    ]
    for i, (c, label, color) in enumerate(cols):
        if c in leakage:
            ax.bar(x + (i - 1.5) * 0.2, leakage[c], 0.2, color=color, label=label)
    ax.set_xticks(x, [str(m)[:7] for m in leakage["month"]])
    ax.set_ylabel("mean pinball loss, $/MWh")
    ax.set_title("Shuffle-the-target test: a leaking pipeline would keep its skill")
    ax.legend()
    fig.tight_layout()
    p = out_dir / "W8-5-leakage.png"
    fig.savefig(p)
    plt.close(fig)
    return p
