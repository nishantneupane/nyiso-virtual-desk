"""Research note A: the day-ahead premium (DART = DA - RT) by zone, 2021 to 2026.

Everything here reads the store and returns DataFrames; `make_figures` renders the four charts
for the note. Hourly DA against hourly-integrated RT, no charges unless stated.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from nyiso_desk.config import TZ
from nyiso_desk.store import Store

SEASON = {
    12: "winter",
    1: "winter",
    2: "winter",
    3: "spring",
    4: "spring",
    5: "spring",
    6: "summer",
    7: "summer",
    8: "summer",
    9: "autumn",
    10: "autumn",
    11: "autumn",
}
ZONE_ORDER = [
    "WEST",
    "GENESE",
    "CENTRL",
    "NORTH",
    "MHK VL",
    "CAPITL",
    "HUD VL",
    "MILLWD",
    "DUNWOD",
    "N.Y.C.",
    "LONGIL",
]


def load_dart(store: Store, start: str, end: str) -> pd.DataFrame:
    """Hourly DA and RT by zone with components; dart = da - rt."""
    df = store.query(
        """
        SELECT d.interval_start, d.node_name AS zone, d.lmp AS da, r.lmp AS rt,
               d.energy AS energy_da, d.congestion AS cong_da, d.loss AS loss_da,
               r.energy AS energy_rt, r.congestion AS cong_rt, r.loss AS loss_rt
        FROM lmp_da_hourly d JOIN lmp_rt_hourly r USING (interval_start, node_id)
        WHERE d.interval_start >= ? AND d.interval_start < ?
        """,
        [pd.Timestamp(start, tz=TZ).tz_convert("UTC"), pd.Timestamp(end, tz=TZ).tz_convert("UTC")],
    )
    df["interval_start"] = pd.to_datetime(df["interval_start"], utc=True).dt.tz_convert(TZ)
    df["dart"] = df["da"] - df["rt"]
    df["year"] = df["interval_start"].dt.year
    df["month"] = df["interval_start"].dt.month
    df["hour"] = df["interval_start"].dt.hour
    df["season"] = df["month"].map(SEASON)
    df["peak"] = df["hour"].between(7, 22)
    return df.sort_values(["zone", "interval_start"]).reset_index(drop=True)


def by_zone_year(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby(["zone", "year"])
    out = g.agg(
        hours=("dart", "size"),
        da_mean=("da", "mean"),
        rt_mean=("rt", "mean"),
        dart_mean=("dart", "mean"),
        dart_median=("dart", "median"),
        dart_sd=("dart", "std"),
        dart_skew=("dart", "skew"),
        p_da_gt_rt=("dart", lambda s: (s > 0).mean()),
        dart_p05=("dart", lambda s: s.quantile(0.05)),
        dart_p95=("dart", lambda s: s.quantile(0.95)),
        rt_max=("rt", "max"),
    ).reset_index()
    out["dart_kurt"] = g["dart"].apply(pd.Series.kurt).values
    return out


def tail_contribution(df: pd.DataFrame, top_share: float = 0.01) -> pd.DataFrame:
    """How much of each zone-year's mean DART comes from the top 1% of hours by |dart|."""
    rows = []
    for (zone, year), g in df.groupby(["zone", "year"]):
        n = len(g)
        k = max(1, round(n * top_share))
        order = g["dart"].abs().sort_values(ascending=False)
        tail_idx = order.index[:k]
        tail = g.loc[tail_idx, "dart"]
        body = g.drop(index=tail_idx)["dart"]
        rows.append(
            {
                "zone": zone,
                "year": year,
                "hours": n,
                "tail_hours": k,
                "dart_mean": g["dart"].mean(),
                "dart_mean_ex_tail": body.mean(),
                "tail_contribution": tail.sum() / n,
                "p_da_gt_rt_ex_tail": (body > 0).mean(),
            }
        )
    return pd.DataFrame(rows)


def by_hour_season(df: pd.DataFrame, zone: str) -> pd.DataFrame:
    g = df[df["zone"] == zone].groupby(["season", "hour"])
    return g.agg(
        dart_mean=("dart", "mean"),
        dart_median=("dart", "median"),
        p_da_gt_rt=("dart", lambda s: (s > 0).mean()),
    ).reset_index()


def monthly(df: pd.DataFrame) -> pd.DataFrame:
    df = df.assign(ym=df["interval_start"].dt.tz_localize(None).dt.to_period("M").dt.to_timestamp())
    return (
        df.groupby(["zone", "ym"])
        .agg(
            dart_mean=("dart", "mean"),
            p_da_gt_rt=("dart", lambda s: (s > 0).mean()),
            rt_mean=("rt", "mean"),
        )
        .reset_index()
    )


def events(df: pd.DataFrame, zone: str, n: int = 12) -> pd.DataFrame:
    z = df[df["zone"] == zone].assign(day=df["interval_start"].dt.date)
    d = (
        z.groupby("day")
        .agg(
            da_mean=("da", "mean"),
            rt_mean=("rt", "mean"),
            dart_mean=("dart", "mean"),
            rt_max=("rt", "max"),
            dart_min=("dart", "min"),
            hours=("dart", "size"),
        )
        .reset_index()
    )
    d["abs_dart"] = d["dart_mean"].abs()
    return d.sort_values("abs_dart", ascending=False).head(n).drop(columns="abs_dart")


def naive_pnl(df: pd.DataFrame, charge: float = 0.5) -> pd.DataFrame:
    """Cumulative $/MW P&L of selling 1 MW DA every hour (virtual supply) and buying (virtual load)."""
    d = df.sort_values(["zone", "interval_start"]).copy()
    d["vs"] = d["dart"] - charge
    d["vl"] = -d["dart"] - charge
    d["vs_cum"] = d.groupby("zone")["vs"].cumsum()
    d["vl_cum"] = d.groupby("zone")["vl"].cumsum()
    return d[["interval_start", "zone", "vs_cum", "vl_cum"]]


def case_window(
    store: Store, start: str, end: str, zone: str = "N.Y.C.", station: str = "NYC"
) -> pd.DataFrame:
    """Hourly DA, RT, pre-close system load forecast, actual load and temperature for a window."""
    lo, hi = (
        pd.Timestamp(start, tz=TZ).tz_convert("UTC"),
        pd.Timestamp(end, tz=TZ).tz_convert("UTC"),
    )
    px = store.query(
        "SELECT d.interval_start, d.lmp AS da, r.lmp AS rt, d.energy AS energy_da, r.energy AS energy_rt, d.congestion AS cong_da, r.congestion AS cong_rt FROM lmp_da_hourly d JOIN lmp_rt_hourly r USING (interval_start, node_id) WHERE d.node_name = ? AND d.interval_start >= ? AND d.interval_start < ?",
        [zone, lo, hi],
    )
    fc = store.query(
        """
        SELECT interval_start, load_mw AS load_fcst FROM load_forecast WHERE area = 'NYISO' AND interval_start >= ? AND interval_start < ?
          AND publish_time <= (date_trunc('day', interval_start AT TIME ZONE 'America/New_York') - INTERVAL 1 DAY + INTERVAL 5 HOUR) AT TIME ZONE 'America/New_York'
        QUALIFY row_number() OVER (PARTITION BY interval_start ORDER BY publish_time DESC) = 1
        """,
        [lo, hi],
    )
    act = store.query(
        "SELECT interval_start, load_mw AS load_act FROM load_actual_hourly WHERE area = 'NYISO' AND interval_start >= ? AND interval_start < ?",
        [lo, hi],
    )
    wx = store.query(
        "SELECT interval_start, value AS temp_c FROM weather_actual WHERE station = ? AND variable = 'temperature_2m' AND interval_start >= ? AND interval_start < ?",
        [station, lo, hi],
    )
    out = (
        px.merge(fc, on="interval_start", how="left")
        .merge(act, on="interval_start", how="left")
        .merge(wx, on="interval_start", how="left")
    )
    out["interval_start"] = pd.to_datetime(out["interval_start"], utc=True).dt.tz_convert(TZ)
    out["miss_mw"] = out["load_fcst"] - out["load_act"]
    return out.sort_values("interval_start").reset_index(drop=True)


# -- figures -----------------------------------------------------------------------------------
def make_figures(df: pd.DataFrame, out_dir: Path, zone_focus: str = "N.Y.C.") -> list[Path]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(
        {"figure.dpi": 150, "axes.spines.top": False, "axes.spines.right": False, "font.size": 9}
    )
    paths: list[Path] = []

    # 1. Mean and median DART by zone and year
    zy = by_zone_year(df)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
    for ax, col, title in (
        (axes[0], "dart_mean", "Mean DA - RT ($/MWh)"),
        (axes[1], "dart_median", "Median DA - RT ($/MWh)"),
    ):
        piv = zy.pivot(index="zone", columns="year", values=col).reindex(ZONE_ORDER)
        piv.plot.barh(ax=ax, width=0.85, colormap="viridis")
        ax.axvline(0, color="black", lw=0.8)
        ax.set_title(title)
        ax.set_ylabel("")
        ax.legend(title="year", fontsize=7, ncol=2)
    fig.suptitle("The day-ahead premium is a median story, not a mean story", y=1.02)
    p = out_dir / "A1-dart-by-zone-year.png"
    fig.savefig(p, bbox_inches="tight")
    plt.close(fig)
    paths.append(p)

    # 2. Hour-of-day by season, focus zone
    hs = by_hour_season(df, zone_focus)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for season, color in (
        ("winter", "tab:blue"),
        ("spring", "tab:green"),
        ("summer", "tab:red"),
        ("autumn", "tab:orange"),
    ):
        s = hs[hs["season"] == season].set_index("hour")
        axes[0].plot(s.index, s["dart_mean"], label=season, color=color)
        axes[1].plot(s.index, s["p_da_gt_rt"], label=season, color=color)
    axes[0].axhline(0, color="black", lw=0.8)
    axes[0].set_title(f"{zone_focus}: mean DA - RT by hour (USD/MWh)")
    axes[1].axhline(0.5, color="black", lw=0.8)
    axes[1].set_title(f"{zone_focus}: share of hours DA > RT")
    for ax in axes:
        ax.set_xlabel("hour beginning (ET)")
        ax.set_xticks(range(0, 24, 3))
    axes[0].legend(fontsize=8)
    p = out_dir / "A2-hour-season.png"
    fig.savefig(p, bbox_inches="tight")
    plt.close(fig)
    paths.append(p)

    # 3. Monthly hit rate versus monthly mean, focus zone
    m = monthly(df)
    mz = m[m["zone"] == zone_focus].set_index("ym")
    fig, ax1 = plt.subplots(figsize=(11, 4))
    ax1.bar(
        mz.index,
        mz["dart_mean"],
        width=20,
        color=["tab:green" if v >= 0 else "tab:red" for v in mz["dart_mean"]],
        alpha=0.8,
    )
    ax1.axhline(0, color="black", lw=0.8)
    ax1.set_ylabel("mean DA - RT, USD/MWh")
    ax2 = ax1.twinx()
    ax2.plot(mz.index, mz["p_da_gt_rt"], color="black", lw=1.2, marker=".", ms=3)
    ax2.axhline(0.5, color="grey", lw=0.8, ls="--")
    ax2.set_ylim(0.3, 0.8)
    ax2.set_ylabel("share of hours DA > RT")
    ax2.spines["right"].set_visible(True)
    ax1.set_title(
        f"{zone_focus}: day-ahead wins most hours (line) and still loses many months (bars)"
    )
    p = out_dir / "A3-monthly-hitrate-vs-mean.png"
    fig.savefig(p, bbox_inches="tight")
    plt.close(fig)
    paths.append(p)

    # 4. Cumulative naive P&L per MW, selected zones, with charges
    pnl = naive_pnl(df, charge=0.5)
    fig, ax = plt.subplots(figsize=(11, 4))
    for zone, color in (
        ("N.Y.C.", "tab:red"),
        ("WEST", "tab:blue"),
        ("CAPITL", "tab:green"),
        ("LONGIL", "tab:purple"),
    ):
        z = pnl[pnl["zone"] == zone].set_index("interval_start")
        ax.plot(z.index, z["vs_cum"] / 1000, label=f"{zone}: sell DA every hour", color=color)
    ax.axhline(0, color="black", lw=0.8)
    ax.set_ylabel("cumulative P&L, thousand USD per MW\n(after 0.50 USD/MWh charges)")
    ax.set_title("A 1 MW virtual supply position held every hour since 2021")
    ax.legend(fontsize=8)
    p = out_dir / "A4-naive-cumulative-pnl.png"
    fig.savefig(p, bbox_inches="tight")
    plt.close(fig)
    paths.append(p)
    return paths
