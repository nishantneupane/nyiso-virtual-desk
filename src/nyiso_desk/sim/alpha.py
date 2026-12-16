"""Is the ladder's P&L distinguishable from luck, and from selling the premium blind?

Two questions a backtest Sharpe does not answer on its own. First, significance: the daily P&L
has a skew near 7 and a kurtosis over 100, so a t-test that assumes a bell curve overstates the
evidence; the honest test resamples the days, and then whole months, since good and bad days
cluster. Second, alpha: the desk sells the day-ahead premium, so part of its return is the
premium itself and not the forecast. The benchmark is the premium with no forecast at all: sell
1 MW of virtual supply in every zone and every hour, settle on the hourly RT, pay the charge.
Regressing the desk's daily P&L on the benchmark's splits the desk into exposure to that premium
(beta) and what is left (alpha).

Everything here runs on the daily series the simulator already produces; nothing is refit.
The benchmark was specified after the backtest had been seen, so it is a check on the result,
not a pre-registered test. The tests are one-sided: the question is whether the mean is above
zero, not whether it differs from zero.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd

from nyiso_desk.config import TZ
from nyiso_desk.store import Store

DEFAULT_DRAWS = 10_000
HELD_OUT_START = "2024-01-01"

SIGNIFICANCE_COLUMNS = [
    "window",
    "days",
    "total_pnl",
    "mean_daily",
    "sd_daily",
    "sharpe",
    "t_stat",
    "p_normal",
    "p_bootstrap_days",
    "p_bootstrap_months",
    "days_positive",
    "skew",
    "kurtosis",
]
ALPHA_COLUMNS = [
    "window",
    "days",
    "benchmark_total",
    "benchmark_sharpe",
    "correlation",
    "beta",
    "beta_blind",
    "alpha_daily",
    "alpha_annual",
    "alpha_se",
    "alpha_t",
    "p_alpha",
]


# -- the benchmark -------------------------------------------------------------------------
def premium_benchmark(store: Store, first: str, last: str, charge: float) -> pd.DataFrame:
    """Daily P&L of selling 1 MW of virtual supply in every zone and hour, net of the charge.

    `first` and `last` are operating days in Eastern time, inclusive. One row per day with
    `pnl` (dollars) and `zone_hours` (how many zone-hours had both prices; 264 on a full day).
    """
    end = (pd.Timestamp(last) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    df = store.query(
        """
        SELECT d.interval_start, d.lmp AS da, r.lmp AS rt
        FROM lmp_da_hourly d JOIN lmp_rt_hourly r USING (interval_start, node_id)
        WHERE d.node_type = 'ZONE' AND r.node_type = 'ZONE'
          AND d.interval_start >= ? AND d.interval_start < ?
        """,
        [pd.Timestamp(first, tz=TZ).tz_convert("UTC"), pd.Timestamp(end, tz=TZ).tz_convert("UTC")],
    )
    if df.empty:
        return pd.DataFrame(columns=["day", "pnl", "zone_hours"])
    local = pd.to_datetime(df["interval_start"], utc=True).dt.tz_convert(TZ)
    df["day"] = local.dt.tz_localize(None).dt.normalize()
    df["pnl"] = df["da"] - df["rt"] - charge
    out = df.groupby("day").agg(pnl=("pnl", "sum"), zone_hours=("pnl", "size")).reset_index()
    return out.sort_values("day").reset_index(drop=True)


# -- significance --------------------------------------------------------------------------
def _p_normal_one_sided(t: float) -> float:
    return 0.5 * math.erfc(t / math.sqrt(2.0))


def significance(
    pnl: pd.Series,
    days: pd.Series,
    window: str = "",
    draws: int = DEFAULT_DRAWS,
    seed: int = 0,
) -> dict:
    """Sharpe, t-statistic and three one-sided p-values for `the mean daily P&L is positive`.

    `p_normal` assumes the mean is normal (the textbook t-test, large n). `p_bootstrap_days`
    resamples days with replacement and reports the share of resampled means at or below zero.
    `p_bootstrap_months` resamples calendar months as blocks, which keeps each month's run of
    days together and is the one to quote when days cluster.
    """
    x = np.asarray(pnl, dtype=float)
    n = len(x)
    if n < 2:
        raise ValueError("significance needs at least two days")
    rng = np.random.default_rng(seed)
    mean, sd = float(x.mean()), float(x.std(ddof=1))
    t = mean / (sd / math.sqrt(n)) if sd > 0 else float("inf")
    draws_days = rng.choice(x, size=(draws, n), replace=True).mean(axis=1)
    months = pd.DatetimeIndex(pd.to_datetime(days)).to_period("M")
    blocks = [x[np.asarray(months == m)] for m in months.unique()]
    k = len(blocks)
    if k >= 2:
        picks = rng.integers(0, k, size=(draws, k))
        draws_months = np.array([np.concatenate([blocks[i] for i in row]).mean() for row in picks])
        p_months = float((draws_months <= 0).mean())
    else:  # one month is one block: resampling it says nothing
        p_months = float("nan")
    centred = x - mean
    m2 = float((centred**2).mean())
    skew = float((centred**3).mean() / m2**1.5) if m2 > 0 else 0.0
    kurt = float((centred**4).mean() / m2**2 - 3.0) if m2 > 0 else 0.0
    return {
        "window": window,
        "days": n,
        "total_pnl": float(x.sum()),
        "mean_daily": mean,
        "sd_daily": sd,
        "sharpe": mean / sd * math.sqrt(365) if sd > 0 else float("inf"),
        "t_stat": t,
        "p_normal": _p_normal_one_sided(t),
        "p_bootstrap_days": float((draws_days <= 0).mean()),
        "p_bootstrap_months": p_months,
        "days_positive": float((x > 0).mean()),
        "skew": skew,
        "kurtosis": kurt,
    }


# -- alpha ---------------------------------------------------------------------------------
def alpha_regression(
    pnl: pd.Series,
    benchmark: pd.Series,
    desk_mwh_per_day: float,
    benchmark_mwh_per_day: float,
    window: str = "",
    draws: int = DEFAULT_DRAWS,
    seed: int = 0,
) -> dict:
    """OLS of the desk's daily P&L on the benchmark's: pnl = alpha + beta * benchmark.

    `alpha_daily` is the intercept, `alpha_annual` its sum over 365 days. The standard error and
    the one-sided p-value come from a pair bootstrap: days are resampled with replacement, the
    regression refit, and `p_alpha` is the share of refits with an intercept at or below zero.
    `beta_blind` is the beta a blind seller of the desk's own volume would carry, which is just
    the ratio of the two volumes, so beta / beta_blind is the share of premium exposure kept.
    """
    y = np.asarray(pnl, dtype=float)
    x = np.asarray(benchmark, dtype=float)
    n = len(y)
    if n != len(x) or n < 3:
        raise ValueError("alpha_regression needs matching series of at least three days")
    design = np.column_stack([np.ones(n), x])
    alpha, beta = np.linalg.lstsq(design, y, rcond=None)[0]
    rng = np.random.default_rng(seed)
    picks = rng.integers(0, n, size=(draws, n))
    alphas = np.empty(draws)
    for i, row in enumerate(picks):
        alphas[i] = np.linalg.lstsq(design[row], y[row], rcond=None)[0][0]
    sd_x = float(x.std(ddof=1))
    return {
        "window": window,
        "days": n,
        "benchmark_total": float(x.sum()),
        "benchmark_sharpe": float(x.mean()) / sd_x * math.sqrt(365) if sd_x > 0 else float("inf"),
        "correlation": float(np.corrcoef(x, y)[0, 1]) if sd_x > 0 else float("nan"),
        "beta": float(beta),
        "beta_blind": desk_mwh_per_day / benchmark_mwh_per_day,
        "alpha_daily": float(alpha),
        "alpha_annual": float(alpha) * 365,
        "alpha_se": float(alphas.std(ddof=1)),
        "alpha_t": float(alpha) / float(alphas.std(ddof=1)),
        "p_alpha": float((alphas <= 0).mean()),
    }


# -- the whole test ------------------------------------------------------------------------
def windows(daily: pd.DataFrame, held_out_start: str = HELD_OUT_START) -> dict[str, pd.DataFrame]:
    """The full window, the held-out window, and the held-out window without its best month."""
    d = daily.copy()
    d["day"] = pd.to_datetime(d["day"])
    held = d[d["day"] >= pd.Timestamp(held_out_start)]
    month = held["day"].dt.to_period("M")
    best = held.groupby(month)["pnl"].sum().idxmax()
    return {
        "full": d,
        "held-out": held,
        f"held-out ex {best}": held[month != best],
    }


def run(daily: pd.DataFrame, benchmark: pd.DataFrame, draws: int = DEFAULT_DRAWS) -> dict:
    """Significance and alpha tables for the three windows, plus the merged daily frame."""
    merged = daily.copy()
    merged["day"] = pd.to_datetime(merged["day"])
    merged = merged.merge(benchmark.rename(columns={"pnl": "benchmark"}), on="day", how="inner")
    if merged.empty:
        raise ValueError("no days in common between the desk's daily P&L and the benchmark")
    sig, alp = [], []
    for name, w in windows(merged).items():
        sig.append(significance(w["pnl"], w["day"], name, draws=draws))
        alp.append(
            alpha_regression(
                w["pnl"],
                w["benchmark"],
                desk_mwh_per_day=float(w["mwh"].mean()),
                benchmark_mwh_per_day=float(w["zone_hours"].mean()),
                window=name,
                draws=draws,
            )
        )
    monthly = (
        merged.assign(month=merged["day"].dt.to_period("M").astype(str))
        .groupby("month")
        .agg(desk=("pnl", "sum"), benchmark=("benchmark", "sum"), mwh=("mwh", "sum"))
        .reset_index()
    )
    return {
        "significance": pd.DataFrame(sig)[SIGNIFICANCE_COLUMNS],
        "alpha": pd.DataFrame(alp)[ALPHA_COLUMNS],
        "monthly": monthly,
        "daily": merged,
    }


# -- figures -------------------------------------------------------------------------------
def make_figures(res: dict, out_dir: Path) -> list[Path]:
    from nyiso_desk.sim.backtest import _style

    plt = _style()
    d = res["daily"]
    written: list[Path] = []

    # 1. the desk against the benchmark scaled to the desk's volume, cumulative, held-out window
    held = d[d["day"] >= pd.Timestamp(HELD_OUT_START)].copy()
    scale = float(held["mwh"].mean()) / float(held["zone_hours"].mean())
    fig, ax = plt.subplots(figsize=(11, 4.2))
    ax.plot(held["day"], held["pnl"].cumsum() / 1e3, label="the ladder", color="tab:blue")
    ax.plot(
        held["day"],
        (held["benchmark"] * scale).cumsum() / 1e3,
        label=f"sell the premium blind at the same volume ({scale:.1f} MW every zone-hour)",
        color="tab:gray",
    )
    ax.plot(
        held["day"],
        held["benchmark"].cumsum() / 1e3,
        label="sell the premium blind, 1 MW every zone-hour",
        color="tab:gray",
        linestyle=":",
    )
    ax.axhline(0, color="black", linewidth=0.6)
    ax.set_ylabel("cumulative net P&L, $ thousand")
    ax.set_title(
        "Held-out window: the ladder against selling the day-ahead premium with no forecast"
    )
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    p = out_dir / "W12-1-benchmark.png"
    fig.savefig(p)
    plt.close(fig)
    written.append(p)

    # 2. monthly desk P&L against monthly benchmark P&L, held-out months, with the fitted line
    m = res["monthly"].copy()
    m = m[m["month"] >= HELD_OUT_START[:7]]
    a = res["alpha"].set_index("window").loc["held-out"]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.scatter(m["benchmark"] / 1e3, m["desk"] / 1e3, s=18, color="tab:blue")
    for _, r in m.nlargest(1, "desk").iterrows():
        ax.annotate(
            r["month"],
            (r["benchmark"] / 1e3, r["desk"] / 1e3),
            fontsize=7,
            xytext=(4, 2),
            textcoords="offset points",
        )
    xs = np.linspace(m["benchmark"].min(), m["benchmark"].max(), 2)
    days = 365 / 12
    ax.plot(
        xs / 1e3, (a["alpha_daily"] * days + a["beta"] * xs) / 1e3, color="tab:red", linewidth=1
    )
    ax.axhline(0, color="black", linewidth=0.6)
    ax.axvline(0, color="black", linewidth=0.6)
    ax.set_xlabel("benchmark, 1 MW sold in every zone-hour: monthly P&L, $ thousand")
    ax.set_ylabel("the ladder: monthly P&L, $ thousand")
    ax.set_title(
        f"Held-out months: alpha ${a['alpha_daily']:,.0f} a day, beta {a['beta']:.2f}, p {a['p_alpha']:.3f}"
    )
    fig.tight_layout()
    p = out_dir / "W12-2-alpha.png"
    fig.savefig(p)
    plt.close(fig)
    written.append(p)
    return written
