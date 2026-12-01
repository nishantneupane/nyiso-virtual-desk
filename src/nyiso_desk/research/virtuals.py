"""Research note B: the NYISO virtual market from the outside.

Inputs, all public: hourly DA and RT zonal prices; NYISO's P-59 Zonal Bid Load report (scheduled
virtual load and virtual supply by zone and hour); the P-30 Daily Energy Report (NYCA virtual MW
offered and scheduled). The market monitor's annual figures are the cross-check: cleared MW per
hour and gross profit per MWh by type, from the 2024 and 2025 State of the Market reports.

Gross profit follows the monitor's definition: virtual supply earns DA - RT per MWh scheduled,
virtual load earns RT - DA, before any charges. Only the eleven internal zones are covered here;
virtual imports and exports at the proxy buses are not in these files.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from nyiso_desk.config import TZ
from nyiso_desk.research.dart import SEASON, ZONE_ORDER, load_dart
from nyiso_desk.store import Store

# Potomac Economics, State of the Market reports (table under Figure A-37, internal zones only).
MONITOR = pd.DataFrame(
    [
        {
            "year": 2024,
            "vs_mw": 1275,
            "vs_profit": 0.82,
            "vl_mw": 1089,
            "vl_profit": -0.64,
            "internal_profit_musd": 3.0,
            "all_profit_musd": 1.8,
        },
        {
            "year": 2025,
            "vs_mw": 1327,
            "vs_profit": 1.25,
            "vl_mw": 1051,
            "vl_profit": 3.39,
            "internal_profit_musd": 45.8,
            "all_profit_musd": 30.3,
        },
    ]
)
# Monitor's convergence statements (Figure 22 text): DA relative to RT, percent, selected zones.
MONITOR_CONVERGENCE_2025 = {"N.Y.C.": -4.7, "LONGIL": -5.6, "CENTRL": -0.7}


def _utc(ts: str) -> pd.Timestamp:
    return pd.Timestamp(ts, tz=TZ).tz_convert("UTC")


def load_virtuals(store: Store, start: str, end: str) -> pd.DataFrame:
    """Scheduled virtual MW by zone-hour joined to DA and RT prices, with gross P&L per side."""
    df = store.query(
        """
        SELECT v.interval_start, v.area AS zone, v.virtual_load_mw AS vl_mw,
               v.virtual_supply_mw AS vs_mw, v.bid_load_mw, v.bilateral_mw, v.price_cap_load_mw,
               d.lmp AS da, r.lmp AS rt
        FROM virtual_zonal_hourly v
        JOIN lmp_da_hourly d ON d.interval_start = v.interval_start AND d.node_name = v.area
        JOIN lmp_rt_hourly r ON r.interval_start = v.interval_start AND r.node_id = d.node_id
        WHERE v.interval_start >= ? AND v.interval_start < ?
        """,
        [_utc(start), _utc(end)],
    )
    df["interval_start"] = pd.to_datetime(df["interval_start"], utc=True).dt.tz_convert(TZ)
    df["dart"] = df["da"] - df["rt"]
    df["vs_pnl"] = df["vs_mw"] * df["dart"]
    df["vl_pnl"] = -df["vl_mw"] * df["dart"]
    df["net_mw"] = df["vs_mw"] - df["vl_mw"]  # net virtual supply
    df["year"] = df["interval_start"].dt.year
    df["month"] = df["interval_start"].dt.month
    df["hour"] = df["interval_start"].dt.hour
    df["season"] = df["month"].map(SEASON)
    return df.sort_values(["zone", "interval_start"]).reset_index(drop=True)


def _rates(g: pd.DataFrame) -> pd.Series:
    vs_mwh, vl_mwh = g["vs_mw"].sum(), g["vl_mw"].sum()
    return pd.Series(
        {
            "hours": len(g),
            "vs_mw": g["vs_mw"].mean(),
            "vl_mw": g["vl_mw"].mean(),
            "net_mw": g["net_mw"].mean(),
            "vs_pnl_musd": g["vs_pnl"].sum() / 1e6,
            "vl_pnl_musd": g["vl_pnl"].sum() / 1e6,
            "pnl_musd": (g["vs_pnl"].sum() + g["vl_pnl"].sum()) / 1e6,
            "vs_profit": g["vs_pnl"].sum() / vs_mwh if vs_mwh else float("nan"),
            "vl_profit": g["vl_pnl"].sum() / vl_mwh if vl_mwh else float("nan"),
            "profit_per_mwh": (g["vs_pnl"].sum() + g["vl_pnl"].sum()) / (vs_mwh + vl_mwh)
            if vs_mwh + vl_mwh
            else float("nan"),
            "p_vs_wins": (g.loc[g["vs_mw"] > 0, "dart"] > 0).mean(),
            "p_vl_wins": (g.loc[g["vl_mw"] > 0, "dart"] < 0).mean(),
        }
    )


def by_year(df: pd.DataFrame) -> pd.DataFrame:
    """NYCA totals by year: mean hourly MW per side and gross P&L, in the monitor's units."""
    hourly = df.groupby(["year", "interval_start"], observed=True).agg(
        vs_mw=("vs_mw", "sum"),
        vl_mw=("vl_mw", "sum"),
        net_mw=("net_mw", "sum"),
        vs_pnl=("vs_pnl", "sum"),
        vl_pnl=("vl_pnl", "sum"),
        dart=("dart", "mean"),
    )
    hourly = hourly.reset_index()
    out = hourly.groupby("year").apply(_rates, include_groups=False).reset_index()
    return out.merge(MONITOR, on="year", how="left", suffixes=("", "_monitor"))


def by_zone_year(df: pd.DataFrame) -> pd.DataFrame:
    out = df.groupby(["zone", "year"]).apply(_rates, include_groups=False).reset_index()
    out["zone"] = pd.Categorical(out["zone"], ZONE_ORDER, ordered=True)
    return out.sort_values(["year", "zone"]).reset_index(drop=True)


def monthly(df: pd.DataFrame) -> pd.DataFrame:
    """Monthly NYCA mean MW per side and gross profit per MWh: the monitor's Figure A-36."""
    d = df.assign(ym=df["interval_start"].dt.tz_localize(None).dt.to_period("M").dt.to_timestamp())
    hourly = (
        d.groupby(["ym", "interval_start"], observed=True)
        .agg(
            vs_mw=("vs_mw", "sum"),
            vl_mw=("vl_mw", "sum"),
            net_mw=("net_mw", "sum"),
            vs_pnl=("vs_pnl", "sum"),
            vl_pnl=("vl_pnl", "sum"),
            dart=("dart", "mean"),
        )
        .reset_index()
    )
    return hourly.groupby("ym").apply(_rates, include_groups=False).reset_index()


def by_hour(df: pd.DataFrame, zone: str | None = None) -> pd.DataFrame:
    d = df if zone is None else df[df["zone"] == zone]
    if zone is None:
        d = (
            d.groupby(["interval_start", "hour"], observed=True)
            .agg(
                vs_mw=("vs_mw", "sum"),
                vl_mw=("vl_mw", "sum"),
                net_mw=("net_mw", "sum"),
                vs_pnl=("vs_pnl", "sum"),
                vl_pnl=("vl_pnl", "sum"),
                dart=("dart", "mean"),
            )
            .reset_index()
        )
    return d.groupby("hour").apply(_rates, include_groups=False).reset_index()


def convergence_by_zone_year(prices: pd.DataFrame) -> pd.DataFrame:
    """The monitor's two statistics plus three of our own, by zone and year.

    pct_diff = (mean DA - mean RT) / mean RT; abs_diff = mean |DA - RT| per hour.
    """
    g = prices.groupby(["zone", "year"])
    out = g.agg(
        hours=("dart", "size"),
        da_mean=("da", "mean"),
        rt_mean=("rt", "mean"),
        abs_diff=("dart", lambda s: s.abs().mean()),
        median_abs_diff=("dart", lambda s: s.abs().median()),
        rmse=("dart", lambda s: (s**2).mean() ** 0.5),
        p_da_gt_rt=("dart", lambda s: (s > 0).mean()),
    ).reset_index()
    out["pct_diff"] = (out["da_mean"] - out["rt_mean"]) / out["rt_mean"] * 100
    out["abs_diff_pct_of_price"] = out["abs_diff"] / out["rt_mean"] * 100
    out["zone"] = pd.Categorical(out["zone"], ZONE_ORDER, ordered=True)
    return out.sort_values(["year", "zone"]).reset_index(drop=True)


def net_position_vs_dart(df: pd.DataFrame, bins: int = 5) -> pd.DataFrame:
    """Does the crowd's net position predict the outcome? Mean DART by quintile of net virtual
    supply (as a share of scheduled bid load), by zone, all years."""
    d = df[df["bid_load_mw"] > 0].copy()
    d["net_share"] = d["net_mw"] / d["bid_load_mw"]
    rows = []
    for zone, g in d.groupby("zone"):
        g = g.assign(q=pd.qcut(g["net_share"], bins, labels=False, duplicates="drop") + 1)
        s = g.groupby("q").agg(
            hours=("dart", "size"),
            net_share=("net_share", "mean"),
            net_mw=("net_mw", "mean"),
            dart_mean=("dart", "mean"),
            dart_median=("dart", "median"),
            p_da_gt_rt=("dart", lambda s: (s > 0).mean()),
        )
        s["zone"] = zone
        rows.append(s.reset_index())
    out = pd.concat(rows, ignore_index=True)
    out["zone"] = pd.Categorical(out["zone"], ZONE_ORDER, ordered=True)
    return out.sort_values(["zone", "q"]).reset_index(drop=True)


def offered_vs_scheduled(store: Store, start: str, end: str) -> pd.DataFrame:
    """NYCA virtual MW offered and scheduled by month, with clearing shares (P-30)."""
    df = store.query(
        """
        SELECT interval_start, virtual_load_offered_mw AS vl_off, virtual_load_scheduled_mw AS vl_sch,
               virtual_supply_offered_mw AS vs_off, virtual_supply_scheduled_mw AS vs_sch,
               total_load_scheduled_mw, load_forecast_mw
        FROM dam_energy_hourly WHERE interval_start >= ? AND interval_start < ?
        """,
        [_utc(start), _utc(end)],
    )
    if df.empty:
        return df
    df["interval_start"] = pd.to_datetime(df["interval_start"], utc=True).dt.tz_convert(TZ)
    df["ym"] = df["interval_start"].dt.tz_localize(None).dt.to_period("M").dt.to_timestamp()
    out = (
        df.groupby("ym")
        .agg(
            hours=("vl_off", "size"),
            vl_offered=("vl_off", "mean"),
            vl_scheduled=("vl_sch", "mean"),
            vs_offered=("vs_off", "mean"),
            vs_scheduled=("vs_sch", "mean"),
        )
        .reset_index()
    )
    out["vl_cleared_share"] = out["vl_scheduled"] / out["vl_offered"]
    out["vs_cleared_share"] = out["vs_scheduled"] / out["vs_offered"]
    out["year"] = out["ym"].dt.year
    return out


def net_scheduled_load(store: Store, start: str, end: str) -> pd.DataFrame:
    """Day-ahead net scheduled load (physical + virtual load - virtual supply) as a share of actual
    NYCA load in the daily peak hour, by year: the monitor's Figure 23 for NYCA."""
    df = store.query(
        """
        WITH a AS (
            SELECT interval_start, load_mw AS actual FROM load_actual_hourly WHERE area = 'NYISO'
        ), x AS (
            SELECT d.interval_start, d.total_load_scheduled_mw AS physical,
                   d.virtual_load_scheduled_mw AS vl, d.virtual_supply_scheduled_mw AS vs, a.actual,
                   (d.interval_start AT TIME ZONE 'America/New_York')::date AS dd
            FROM dam_energy_hourly d JOIN a USING (interval_start)
            WHERE d.interval_start >= ? AND d.interval_start < ?
        )
        SELECT * FROM x QUALIFY row_number() OVER (PARTITION BY dd ORDER BY actual DESC) = 1
        """,
        [_utc(start), _utc(end)],
    )
    if df.empty:
        return df
    df["year"] = pd.to_datetime(df["dd"]).dt.year
    df["net_scheduled"] = df["physical"] + df["vl"] - df["vs"]
    out = df.groupby("year").agg(
        days=("dd", "size"),
        physical_pct=("physical", "sum"),
        vl_pct=("vl", "sum"),
        vs_pct=("vs", "sum"),
        net_pct=("net_scheduled", "sum"),
        actual=("actual", "sum"),
    )
    for c in ("physical_pct", "vl_pct", "vs_pct", "net_pct"):
        out[c] = out[c] / out["actual"] * 100
    return out.drop(columns="actual").reset_index()


# -- figures --------------------------------------------------------------------------------------
def _style():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update(
        {"figure.dpi": 150, "axes.spines.top": False, "axes.spines.right": False, "font.size": 9}
    )
    return plt


def make_figures(
    df: pd.DataFrame, prices: pd.DataFrame, out_dir: Path, zone_focus: str = "N.Y.C."
) -> list[Path]:
    plt = _style()
    out_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []

    # B1: where the virtuals are, by zone and year, and what they earned
    zy = by_zone_year(df)
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.5))
    for ax, col, title in (
        (axes[0], "vs_mw", "Scheduled virtual supply, mean MW per hour"),
        (axes[1], "vl_mw", "Scheduled virtual load, mean MW per hour"),
        (axes[2], "profit_per_mwh", "Gross profit, USD per MWh scheduled"),
    ):
        piv = zy.pivot(index="zone", columns="year", values=col).reindex(ZONE_ORDER)
        piv.plot.barh(ax=ax, width=0.85, colormap="viridis", legend=(ax is axes[0]))
        ax.axvline(0, color="black", lw=0.8)
        ax.set_title(title)
        ax.set_ylabel("")
    axes[0].legend(title="year", fontsize=7, ncol=2)
    fig.suptitle("Virtual activity concentrates downstate; the money did not, until 2025", y=1.02)
    p = out_dir / "B1-virtuals-by-zone-year.png"
    fig.savefig(p, bbox_inches="tight")
    plt.close(fig)
    paths.append(p)

    # B2: monthly volumes and profitability (the monitor's Figure A-36, six years long)
    m = monthly(df).set_index("ym")
    fig, ax1 = plt.subplots(figsize=(12, 4.5))
    ax1.bar(m.index, m["vs_mw"], width=20, color="tab:blue", alpha=0.7, label="virtual supply (MW)")
    ax1.bar(
        m.index,
        -m["vl_mw"],
        width=20,
        color="tab:orange",
        alpha=0.7,
        label="virtual load (MW, shown negative)",
    )
    ax1.axhline(0, color="black", lw=0.8)
    ax1.set_ylabel("mean scheduled MW per hour")
    ax2 = ax1.twinx()
    ax2.plot(
        m.index,
        m["vs_profit"],
        color="tab:blue",
        lw=1.3,
        marker=".",
        ms=3,
        label="VS profit, USD/MWh",
    )
    ax2.plot(
        m.index,
        m["vl_profit"],
        color="tab:orange",
        lw=1.3,
        marker=".",
        ms=3,
        label="VL profit, USD/MWh",
    )
    ax2.axhline(0, color="grey", lw=0.8, ls="--")
    ax2.set_ylabel("gross profit, USD per MWh")
    ax2.spines["right"].set_visible(True)
    ax1.legend(fontsize=7, loc="upper left")
    ax2.legend(fontsize=7, loc="upper right")
    ax1.set_title("Scheduled virtuals at the eleven zones and what they earned, by month")
    p = out_dir / "B2-monthly-volumes-profit.png"
    fig.savefig(p, bbox_inches="tight")
    plt.close(fig)
    paths.append(p)

    # B3: hour-of-day profile, all zones and the focus zone
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    for ax, zone in ((axes[0], None), (axes[1], zone_focus)):
        h = by_hour(df, zone).set_index("hour")
        ax.bar(h.index - 0.2, h["vs_mw"], 0.4, color="tab:blue", label="virtual supply MW")
        ax.bar(h.index + 0.2, h["vl_mw"], 0.4, color="tab:orange", label="virtual load MW")
        ax.set_xticks(range(0, 24, 3))
        ax.set_xlabel("hour beginning (ET)")
        ax.set_title("All zones" if zone is None else zone)
        axb = ax.twinx()
        axb.plot(
            h.index,
            h["profit_per_mwh"],
            color="black",
            lw=1.2,
            marker=".",
            ms=3,
            label="gross profit USD/MWh",
        )
        axb.axhline(0, color="grey", lw=0.8, ls="--")
        axb.spines["right"].set_visible(True)
        if ax is axes[1]:
            axb.set_ylabel("gross profit, USD/MWh")
    axes[0].set_ylabel("mean scheduled MW")
    axes[0].legend(fontsize=7, loc="upper left")
    fig.suptitle("Virtual volume and profit by hour of day, all years", y=1.02)
    p = out_dir / "B3-hour-of-day.png"
    fig.savefig(p, bbox_inches="tight")
    plt.close(fig)
    paths.append(p)

    # B4: convergence by zone and year, the monitor's two statistics
    cz = convergence_by_zone_year(prices)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    for ax, col, title in (
        (axes[0], "pct_diff", "(mean DA - mean RT) / mean RT, percent"),
        (axes[1], "abs_diff_pct_of_price", "mean |DA - RT| per hour, percent of mean RT price"),
    ):
        piv = cz.pivot(index="zone", columns="year", values=col).reindex(ZONE_ORDER)
        piv.plot.barh(ax=ax, width=0.85, colormap="viridis", legend=(ax is axes[0]))
        ax.axvline(0, color="black", lw=0.8)
        ax.set_title(title)
        ax.set_ylabel("")
    axes[0].legend(title="year", fontsize=7, ncol=2)
    fig.suptitle(
        "Convergence by the monitor's two statistics: the sign improved, the dispersion did not",
        y=1.02,
    )
    p = out_dir / "B4-convergence-by-zone-year.png"
    fig.savefig(p, bbox_inches="tight")
    plt.close(fig)
    paths.append(p)

    # B5: does the net position predict the spread?
    q = net_position_vs_dart(df)
    fig, ax = plt.subplots(figsize=(10, 4.5))
    for zone, color in (
        ("N.Y.C.", "tab:red"),
        ("LONGIL", "tab:purple"),
        ("HUD VL", "tab:green"),
        ("CAPITL", "tab:olive"),
        ("WEST", "tab:blue"),
        ("CENTRL", "tab:cyan"),
    ):
        z = q[q["zone"] == zone]
        ax.plot(z["q"], z["dart_mean"], marker="o", ms=4, color=color, label=zone)
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xticks([1, 2, 3, 4, 5])
    ax.set_xticklabels(["most net\nvirtual load", "2", "3", "4", "most net\nvirtual supply"])
    ax.set_ylabel("mean DA - RT, USD/MWh")
    ax.set_title(
        "Mean DA - RT by quintile of the crowd's net virtual position (net supply / bid load)"
    )
    ax.legend(fontsize=8, ncol=3)
    p = out_dir / "B5-net-position-vs-dart.png"
    fig.savefig(p, bbox_inches="tight")
    plt.close(fig)
    paths.append(p)
    return paths


def load_prices(store: Store, start: str, end: str) -> pd.DataFrame:
    return load_dart(store, start, end)
