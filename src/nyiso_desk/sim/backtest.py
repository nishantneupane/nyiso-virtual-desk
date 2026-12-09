"""Clear the ladder against the DA LBMP, settle on the hourly integrated RT LBMP, score the P&L.

Clearing: a virtual supply offer clears when DA >= offer; a virtual load bid when DA <= bid.
The desk is a price taker: its MW do not move the DA price (Week 8 tests partial clearing).
Settlement: NYISO settles virtuals on the zonal real-time LBMP integrated over the hour, which
is the hourly file in `lmp_rt_hourly` (a duration-weighted mean of the posted 5-minute prices
comes within about a dollar on average and still misses spike hours, so the posted hourly file
is the reference). Charges are a flat $/MWh on cleared MWh.

Scores are on the daily net P&L over every day of the test window, including days with no
cleared MWh. Sharpe is annualised by sqrt(365): power markets trade every day.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd

from nyiso_desk.model.baselines import hour_block
from nyiso_desk.research.dart import SEASON, ZONE_ORDER

DAYS_PER_YEAR = 365


def settle_bids(bids: pd.DataFrame, charge: float) -> pd.DataFrame:
    """Every placed step with its clearing flag, cleared MWh, gross and net P&L, and labels."""
    df = bids.dropna(subset=["da", "rt"]).copy()
    vs = df["side"].eq("VS").to_numpy()
    df["cleared"] = np.where(vs, df["da"] >= df["price"], df["da"] <= df["price"])
    df["mwh"] = np.where(df["cleared"], df["mw"], 0.0)
    df["dart"] = df["da"] - df["rt"]
    per_mwh = np.where(vs, df["dart"], -df["dart"])
    df["pnl_gross"] = df["mwh"] * per_mwh
    df["charges"] = df["mwh"] * charge
    df["pnl"] = df["pnl_gross"] - df["charges"]
    df["tail"] = (df["rt"] > df["q95"]) | (df["rt"] < df["q05"])
    df["outcome"] = np.where(df["tail"], "tail event", "inside the 90% band")
    day = pd.to_datetime(df["day"])
    df["year"] = day.dt.year
    df["month"] = day.dt.to_period("M").dt.to_timestamp()
    df["season"] = day.dt.month.map(SEASON)
    df["block"] = hour_block(df["hour"])
    df["zone"] = pd.Categorical(df["zone"], ZONE_ORDER, ordered=True)
    return df


def daily_pnl(settled: pd.DataFrame) -> pd.DataFrame:
    """Net P&L by calendar day over the whole window; days with nothing cleared count as zero."""
    d = settled.assign(day=pd.to_datetime(settled["day"]))
    g = d.groupby("day").agg(
        pnl=("pnl", "sum"),
        pnl_gross=("pnl_gross", "sum"),
        charges=("charges", "sum"),
        mwh=("mwh", "sum"),
        n_bids=("mw", "size"),
        n_cleared=("cleared", "sum"),
        tail_pnl=("pnl", lambda s: s[d.loc[s.index, "tail"]].sum()),
    )
    idx = pd.date_range(d["day"].min(), d["day"].max(), freq="D")
    g = g.reindex(idx).fillna(0.0)
    g.index.name = "day"
    g["cum_pnl"] = g["pnl"].cumsum()
    g["drawdown"] = g["cum_pnl"] - g["cum_pnl"].cummax()
    return g.reset_index()


def drawdown(daily: pd.DataFrame) -> dict:
    cum = daily["cum_pnl"]
    dd = daily["drawdown"]
    trough = int(dd.idxmin())
    peak = int(cum.loc[:trough].idxmax())
    after = cum.loc[trough:]
    recovered = after[after >= cum.loc[peak]]
    rec = daily.loc[int(recovered.index[0]), "day"] if len(recovered) else pd.NaT
    return {
        # a magnitude: -dd.min() would be -0.0, which prints as $-0, when nothing has been lost
        "max_drawdown": abs(float(dd.min())),
        "drawdown_peak": daily.loc[peak, "day"],
        "drawdown_trough": daily.loc[trough, "day"],
        "drawdown_recovered": rec,
        "drawdown_days": int(trough - peak),
    }


def metrics(daily: pd.DataFrame, settled: pd.DataFrame) -> dict:
    """The numbers the plan asks for: Sharpe, hit rates, P&L per cleared MWh, drawdown, worst day."""
    trades = settled[settled["cleared"]]
    pnl = daily["pnl"]
    active = daily[daily["mwh"] > 0]
    worst = daily.loc[pnl.idxmin()]
    best = daily.loc[pnl.idxmax()]
    top = pnl.sort_values(ascending=False)
    n_top = max(1, math.ceil(0.01 * len(pnl)))
    total = float(pnl.sum())
    out = {
        "days": len(daily),
        "first_day": daily["day"].min(),
        "last_day": daily["day"].max(),
        "total_pnl": total,
        "total_gross": float(daily["pnl_gross"].sum()),
        "total_charges": float(daily["charges"].sum()),
        "total_mwh": float(daily["mwh"].sum()),
        "pnl_per_mwh": total / daily["mwh"].sum() if daily["mwh"].sum() else float("nan"),
        "gross_per_mwh": daily["pnl_gross"].sum() / daily["mwh"].sum()
        if daily["mwh"].sum()
        else float("nan"),
        "bids_placed": len(settled),
        "bids_cleared": len(trades),
        "clear_rate": float(settled["cleared"].mean()),
        "mean_mw_per_step": float(settled["mw"].mean()),
        "mwh_per_day": float(daily["mwh"].mean()),
        "hit_rate_steps": float((trades["pnl"] > 0).mean()) if len(trades) else float("nan"),
        "hit_rate_days": float((active["pnl"] > 0).mean()) if len(active) else float("nan"),
        "mean_daily_pnl": float(pnl.mean()),
        "std_daily_pnl": float(pnl.std(ddof=1)),
        "sharpe": float(pnl.mean() / pnl.std(ddof=1) * math.sqrt(DAYS_PER_YEAR))
        if pnl.std(ddof=1) > 0
        else float("nan"),
        "worst_day": worst["day"],
        "worst_day_pnl": float(worst["pnl"]),
        "best_day": best["day"],
        "best_day_pnl": float(best["pnl"]),
        "top1pct_days_share": float(top.iloc[:n_top].sum() / total) if total else float("nan"),
        "tail_pnl_share": float(trades.loc[trades["tail"], "pnl"].sum() / total)
        if total
        else float("nan"),
    }
    out.update(drawdown(daily))
    return out


def attribution(settled: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    """Cleared MWh, net P&L, P&L per MWh, hit rate and share of total P&L by any grouping."""
    trades = settled[settled["cleared"]]
    total = trades["pnl"].sum()
    g = trades.groupby(by, observed=True, sort=True)
    out = g.agg(
        n=("pnl", "size"),
        mwh=("mwh", "sum"),
        pnl=("pnl", "sum"),
        pnl_gross=("pnl_gross", "sum"),
        hit_rate=("pnl", lambda s: (s > 0).mean()),
        tail_pnl=("pnl", lambda s: s[trades.loc[s.index, "tail"]].sum()),
    ).reset_index()
    out["pnl_per_mwh"] = out["pnl"] / out["mwh"]
    out["pnl_share"] = out["pnl"] / total if total else float("nan")
    return out


def adverse_selection(settled: pd.DataFrame) -> pd.DataFrame:
    """What clearing tells you: how real time moved against the forecast once the DA let a step in.

    For each side and level: the nominal chance the step is in the money (the level itself for
    supply, one minus it for load), the realised share of cleared steps that ended in the money
    before charges, the mean of RT minus the forecast median over cleared steps against its mean
    over every placed step, and the mean DART the cleared steps were paid.
    """
    rows = []
    for (side, level), g in settled.groupby(["side", "level"], sort=True):
        c = g[g["cleared"]]
        if side == "VS":
            nominal = level
            in_money = (c["rt"] < c["da"]).mean() if len(c) else float("nan")
        else:
            nominal = 1 - level
            in_money = (c["rt"] > c["da"]).mean() if len(c) else float("nan")
        rows.append(
            {
                "side": side,
                "level": level,
                "placed": len(g),
                "cleared": len(c),
                "clear_rate": len(c) / len(g) if len(g) else float("nan"),
                "nominal_p_in_money": nominal,
                "realised_p_in_money": in_money,
                "rt_minus_median_all": float((g["rt"] - g["q50"]).mean()),
                "rt_minus_median_cleared": float((c["rt"] - c["q50"]).mean())
                if len(c)
                else float("nan"),
                "mean_dart_cleared": float(c["dart"].mean()) if len(c) else float("nan"),
                "pnl_per_mwh": float(c["pnl"].sum() / c["mwh"].sum()) if len(c) else float("nan"),
            }
        )
    return pd.DataFrame(rows)


def worst_days(settled: pd.DataFrame, daily: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """The n worst days with where the loss came from."""
    trades = settled[settled["cleared"]].assign(day=lambda d: pd.to_datetime(d["day"]))
    rows = []
    for _, r in daily.nsmallest(n, "pnl").iterrows():
        t = trades[trades["day"] == r["day"]]
        by_zone = t.groupby("zone", observed=True)["pnl"].sum().sort_values()
        by_side = t.groupby("side")["pnl"].sum()
        rows.append(
            {
                "day": r["day"].date(),
                "pnl": r["pnl"],
                "mwh": r["mwh"],
                "worst_zone": by_zone.index[0] if len(by_zone) else None,
                "worst_zone_pnl": by_zone.iloc[0] if len(by_zone) else float("nan"),
                "vs_pnl": by_side.get("VS", 0.0),
                "vl_pnl": by_side.get("VL", 0.0),
                "tail_share": t.loc[t["tail"], "pnl"].sum() / r["pnl"]
                if r["pnl"]
                else float("nan"),
                "max_rt": t["rt"].max(),
                "hours_cleared": t["hour"].nunique(),
            }
        )
    return pd.DataFrame(rows)


def crowd_comparison(settled: pd.DataFrame, crowd_by_year: pd.DataFrame) -> pd.DataFrame:
    """Our gross and net $/MWh by year and side next to the scheduled market's gross $/MWh."""
    ours = attribution(settled, ["year", "side"])
    ours["gross_per_mwh"] = ours["pnl_gross"] / ours["mwh"]
    wide = ours.pivot(index="year", columns="side", values=["gross_per_mwh", "pnl_per_mwh", "mwh"])
    wide.columns = [f"{a}_{b.lower()}" for a, b in wide.columns]
    wide = wide.reset_index()
    crowd = crowd_by_year[["year", "vs_profit", "vl_profit", "vs_mw", "vl_mw"]].rename(
        columns={
            "vs_profit": "crowd_gross_per_mwh_vs",
            "vl_profit": "crowd_gross_per_mwh_vl",
            "vs_mw": "crowd_vs_mw",
            "vl_mw": "crowd_vl_mw",
        }
    )
    return wide.merge(crowd, on="year", how="left")


# -- figures ---------------------------------------------------------------------------------


def _style():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"figure.dpi": 150, "axes.spines.top": False, "axes.spines.right": False})
    return plt


def make_figures(settled: pd.DataFrame, daily: pd.DataFrame, out_dir: Path) -> list[Path]:
    plt = _style()
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    trades = settled[settled["cleared"]]

    # W7-1 cumulative P&L and drawdown
    fig, (a, b) = plt.subplots(
        2, 1, figsize=(11, 5.5), sharex=True, gridspec_kw={"height_ratios": [3, 1]}
    )
    a.plot(daily["day"], daily["cum_pnl"] / 1e3, color="black", lw=1.4, label="net of charges")
    a.plot(
        daily["day"],
        (daily["pnl_gross"]).cumsum() / 1e3,
        color="grey",
        lw=0.9,
        ls="--",
        label="gross",
    )
    a.set_ylabel("cumulative P&L, $ thousand")
    a.set_title("Paper P&L of the ladder, 2022 to November 2026, walk-forward quantiles")
    a.legend(loc="upper left")
    b.fill_between(daily["day"], daily["drawdown"] / 1e3, 0, color="firebrick", alpha=0.5)
    b.set_ylabel("drawdown, $k")
    fig.tight_layout()
    p = out_dir / "W7-1-cumulative-pnl.png"
    fig.savefig(p)
    plt.close(fig)
    paths.append(p)

    # W7-2 P&L per MWh by zone and side
    bz = attribution(settled, ["zone", "side"])
    fig, ax = plt.subplots(figsize=(11, 4.2))
    x = np.arange(len(ZONE_ORDER))
    for i, (side, color) in enumerate((("VS", "steelblue"), ("VL", "darkorange"))):
        s = bz[bz["side"] == side].set_index("zone").reindex(ZONE_ORDER)
        ax.bar(x + (i - 0.5) * 0.38, s["pnl_per_mwh"], 0.38, color=color, label=f"{side}")
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xticks(x, ZONE_ORDER)
    ax.set_ylabel("net P&L per cleared MWh, $")
    ax.set_title("By zone and side (VS: virtual supply, VL: virtual load)")
    ax.legend()
    fig.tight_layout()
    p = out_dir / "W7-2-by-zone-side.png"
    fig.savefig(p)
    plt.close(fig)
    paths.append(p)

    # W7-3 by hour of day: P&L per MWh and cleared MWh
    bh = attribution(settled, ["hour"]).set_index("hour").reindex(range(24))
    fig, ax = plt.subplots(figsize=(11, 4.2))
    ax.bar(bh.index, bh["pnl_per_mwh"], color="black", width=0.7)
    ax.axhline(0, color="black", lw=0.8)
    ax.axvspan(12.5, 19.5, color="gold", alpha=0.15)
    ax.set_ylabel("net P&L per cleared MWh, $")
    ax.set_xlabel("hour beginning (ET)")
    ax2 = ax.twinx()
    ax2.plot(bh.index, bh["mwh"] / 1e3, color="steelblue", marker="o", ms=3)
    ax2.set_ylabel("cleared MWh, thousand", color="steelblue")
    ax.set_title("By hour of day, all zones; 13:00-19:00 shaded")
    fig.tight_layout()
    p = out_dir / "W7-3-by-hour.png"
    fig.savefig(p)
    plt.close(fig)
    paths.append(p)

    # W7-4 monthly P&L split by outcome inside the band or in the tail
    bm = attribution(settled, ["month", "outcome"]).pivot(
        index="month", columns="outcome", values="pnl"
    )
    bm = bm.fillna(0.0) / 1e3
    fig, ax = plt.subplots(figsize=(11, 4.2))
    for i, (col, color) in enumerate(
        (("inside the 90% band", "steelblue"), ("tail event", "firebrick"))
    ):
        if col in bm:
            ax.bar(
                bm.index + pd.Timedelta(days=7 + 14 * i),
                bm[col],
                width=13,
                color=color,
                label=col,
            )
    ax.axhline(0, color="black", lw=0.8)
    ax.set_ylabel("net P&L, $ thousand")
    ax.set_title("Monthly P&L: hours the forecast band covered against hours it did not")
    ax.legend()
    fig.tight_layout()
    p = out_dir / "W7-4-monthly-tail.png"
    fig.savefig(p)
    plt.close(fig)
    paths.append(p)

    # W7-5 sizing: mean MW per placed step by month and side, and cleared MWh per day
    sz = settled.groupby(["month", "side"])["mw"].mean().unstack()
    fig, ax = plt.subplots(figsize=(11, 4.2))
    for side, color in (("VS", "steelblue"), ("VL", "darkorange")):
        if side in sz:
            ax.plot(sz.index, sz[side], color=color, label=f"{side} mean MW per step")
    ax.set_ylabel("MW per step")
    ax.set_ylim(0, None)
    ax2 = ax.twinx()
    md = daily.assign(month=daily["day"].dt.to_period("M").dt.to_timestamp())
    ax2.plot(
        md.groupby("month")["mwh"].mean().index,
        md.groupby("month")["mwh"].mean(),
        color="grey",
        ls="--",
        label="cleared MWh per day",
    )
    ax2.set_ylabel("cleared MWh per day", color="grey")
    ax.set_title("CVaR sizing: steps shrink when the forecast tail widens")
    ax.legend(loc="upper left")
    fig.tight_layout()
    p = out_dir / "W7-5-sizing.png"
    fig.savefig(p)
    plt.close(fig)
    paths.append(p)

    # W7-6 adverse selection: nominal against realised chance of being in the money
    ad = adverse_selection(settled)
    fig, ax = plt.subplots(figsize=(8, 4.2))
    labels = [f"{s} {lvl:.2f}" for s, lvl in zip(ad["side"], ad["level"])]
    x = np.arange(len(ad))
    ax.bar(
        x - 0.2, ad["nominal_p_in_money"], 0.4, color="lightgrey", label="nominal, if calibrated"
    )
    ax.bar(
        x + 0.2, ad["realised_p_in_money"], 0.4, color="black", label="realised on cleared steps"
    )
    ax.set_xticks(x, labels)
    ax.set_ylabel("share of cleared steps in the money")
    ax.set_ylim(0, 1)
    ax.set_title("Adverse selection: what the DA clearing test does to the odds")
    ax.legend()
    fig.tight_layout()
    p = out_dir / "W7-6-adverse-selection.png"
    fig.savefig(p)
    plt.close(fig)
    paths.append(p)
    _ = trades
    return paths
