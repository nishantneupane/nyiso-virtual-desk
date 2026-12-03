"""Research note C: CHPE's first year.

The Champlain Hudson Power Express is a 1,250 MW HVDC line from Hydro-Québec to Astoria, in
Zone J. NYISO's public flows file carries it as the scheduled interface "SCH - HQ_CHPE" from
10 February 2026: posted limit zero through 27 April, test flows from 28 April, the first hour at
1,250 MW on 1 May. This module measures what the line delivered and what moved in Zone J around
it: the congestion component day-ahead and real-time, the city premium over Zone G, the
upstate-downstate basis over Zone A, the interfaces into the city against their limits, which
facilities bound, and the market's virtual positions. The comparison windows are the twelve
months before May 2026, the same months of the year before, and every month since, with the
posted-limit outages (the July cable fault) found from the data and isolated.

Two cautions carry through every table. Hydro-Québec schedules the line into the hours it expects
to be expensive, so hours with the line at full output are not a control group for hours without
it; and seven months of one summer is one weather draw. The before-and-after at matched city load
is the fairest cut this data allows, not a causal estimate.

Sign convention: NYISO's flows file is positive into New York on every scheduled interface, so
CHPE flows are positive and the Chateauguay tie ("SCH - HQ - NY") has been negative, New York
exporting to Québec, since 2025.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from nyiso_desk.config import TZ
from nyiso_desk.research import congestion as C
from nyiso_desk.store import Store

CHPE = "SCH - HQ_CHPE"
HQ_NY = "SCH - HQ - NY"
CITY_INTERFACES = ("CENTRAL EAST - VC", "UPNY CONED", "SPR/DUN-SOUTH")
CAPACITY_MW = 1250.0
FULL_MW = 1200.0  # an hour at or above this is "full output"
IDLE_MW = 100.0  # and below this, with a limit posted, "idle"
ZERO_MW = 10.0  # reported separately: hours with nothing scheduled
OUT_LIMIT_MW = 100.0  # a posted limit below this is an outage
# Same date as sim.risk.CHPE_START: the first hour at 1,250 MW.
CHPE_START = pd.Timestamp("2026-05-01", tz=TZ)
DATA_END = pd.Timestamp("2026-12-01", tz=TZ)  # the store ends 30 November 2026
STATES = ("idle", "part", "full", "out")
LOAD_BINS = [0, 5000, 6000, 7000, 8000, np.inf]
LOAD_LABELS = ["<5,000", "5,000-6,000", "6,000-7,000", "7,000-8,000", ">8,000"]
EVENING = (15, 21)  # hours beginning, inclusive
SPIKE = 20.0  # an RT congestion component above this is a "spike hour"

AGG_COLUMNS = [
    "hours",
    "chpe_mw",
    "nyc_load",
    "j_da",
    "j_rt",
    "dart",
    "cong_da",
    "cong_rt",
    "cong_rt_median",
    "p_cong_rt_spike",
    "jg_da",
    "jg_rt",
    "jg_rt_median",
    "ja_da",
    "ja_rt",
]


@dataclass(frozen=True)
class Windows:
    """The comparison windows around the line's first full hour. All bounds are [start, end)."""

    start: pd.Timestamp = CHPE_START
    end: pd.Timestamp = DATA_END

    @property
    def after(self) -> tuple[pd.Timestamp, pd.Timestamp]:
        return self.start, self.end

    @property
    def same_months_before(self) -> tuple[pd.Timestamp, pd.Timestamp]:
        return self.start - pd.DateOffset(years=1), self.end - pd.DateOffset(years=1)

    @property
    def twelve_before(self) -> tuple[pd.Timestamp, pd.Timestamp]:
        return self.start - pd.DateOffset(years=1), self.start


def _span(lo: pd.Timestamp, hi: pd.Timestamp) -> str:
    """'May - Nov 2026' or 'May 2025 - Apr 2026' for a [lo, hi) window of whole months."""
    last = hi - pd.Timedelta(days=1)
    if (lo.year, lo.month) == (last.year, last.month):
        return f"{lo:%b %Y}"
    if lo.year == last.year:
        return f"{lo:%b} - {last:%b} {lo.year}"
    return f"{lo:%b %Y} - {last:%b %Y}"


def _days(lo: pd.Timestamp, hi: pd.Timestamp) -> str:
    last = hi - pd.Timedelta(days=1)
    if lo.month == last.month:
        return f"{lo.day} - {last.day} {lo:%b %Y}"
    return f"{lo.day} {lo:%b} - {last.day} {last:%b %Y}"


def _month_start(ts: pd.Series) -> pd.Series:
    return ts.dt.tz_localize(None).dt.to_period("M").dt.to_timestamp()


# -- 1. The line --------------------------------------------------------------------------------
def flow_state(flow: pd.Series, limit: pd.Series) -> pd.Series:
    """idle / part / full by scheduled flow; out when the posted limit is (near) zero."""
    s = pd.Series("idle", index=flow.index, dtype=object)
    s[flow >= IDLE_MW] = "part"
    s[flow >= FULL_MW] = "full"
    s[limit.notna() & (limit < OUT_LIMIT_MW)] = "out"
    return s


def chpe_hourly(store: Store, start: str, end: str) -> pd.DataFrame:
    """Hourly mean scheduled flow and posted import limit on CHPE, with the hour's state."""
    h = C.interface_hourly(store, start, end, (CHPE,))
    cols = ["interval_start", "flow_mw", "limit_mw", "n_intervals", "state"]
    if h.empty:
        return pd.DataFrame(columns=cols)
    h = h.rename(columns={"pos_limit_mw": "limit_mw"})
    h["state"] = flow_state(h["flow_mw"], h["limit_mw"])
    return h[cols].sort_values("interval_start").reset_index(drop=True)


def chpe_monthly(hourly: pd.DataFrame) -> pd.DataFrame:
    """By month: energy, capacity factor, hours at full output, idle, out."""
    cols = [
        "month",
        "hours",
        "flow_mw",
        "gwh",
        "capacity_factor",
        "hours_full",
        "hours_zero",
        "hours_out",
        "limit_mw",
        "limit_hours_posted",
    ]
    if hourly.empty:
        return pd.DataFrame(columns=cols)
    h = hourly.assign(month=_month_start(hourly["interval_start"]))
    out = (
        h.groupby("month")
        .agg(
            hours=("flow_mw", "size"),
            flow_mw=("flow_mw", "mean"),
            gwh=("flow_mw", lambda s: s.sum() / 1000.0),
            hours_full=("state", lambda s: int((s == "full").sum())),
            hours_zero=("flow_mw", lambda s: int((s < ZERO_MW).sum())),
            hours_out=("state", lambda s: int((s == "out").sum())),
            limit_mw=("limit_mw", "mean"),
            limit_hours_posted=("limit_mw", lambda s: int((s >= OUT_LIMIT_MW).sum())),
        )
        .reset_index()
    )
    out["capacity_factor"] = out["flow_mw"] / CAPACITY_MW
    return out[cols]


def chpe_daily(hourly: pd.DataFrame) -> pd.DataFrame:
    cols = ["day", "hours", "flow_mw", "flow_max", "limit_mw", "hours_full", "hours_out"]
    if hourly.empty:
        return pd.DataFrame(columns=cols)
    h = hourly.assign(day=hourly["interval_start"].dt.tz_localize(None).dt.normalize())
    out = (
        h.groupby("day")
        .agg(
            hours=("flow_mw", "size"),
            flow_mw=("flow_mw", "mean"),
            flow_max=("flow_mw", "max"),
            limit_mw=("limit_mw", "mean"),
            hours_full=("state", lambda s: int((s == "full").sum())),
            hours_out=("state", lambda s: int((s == "out").sum())),
        )
        .reset_index()
    )
    return out[cols]


def outage_windows(hourly: pd.DataFrame, min_hours: int = 24) -> pd.DataFrame:
    """Runs of consecutive hours with the posted limit near zero, after the first full hour.

    Commissioning gaps before the first 1,250 MW hour are not outages and are left out.
    """
    cols = ["start", "end", "hours", "days"]
    if hourly.empty or not (hourly["state"] == "full").any():
        return pd.DataFrame(columns=cols)
    h = hourly.sort_values("interval_start").reset_index(drop=True)
    first_full = h.loc[h.index[h["state"] == "full"][0], "interval_start"]
    h = h[h["interval_start"] > first_full].reset_index(drop=True)
    out = (h["state"] == "out").to_numpy()
    run_id = np.cumsum(np.r_[True, out[1:] != out[:-1]])
    rows = []
    for rid in np.unique(run_id[out]):
        seg = h[run_id == rid]
        if len(seg) >= min_hours:
            rows.append(
                {
                    "start": seg["interval_start"].iloc[0],
                    "end": seg["interval_start"].iloc[-1] + pd.Timedelta(hours=1),
                    "hours": len(seg),
                    "days": len(seg) / 24.0,
                }
            )
    return pd.DataFrame(rows, columns=cols)


def chpe_by_hour(hourly: pd.DataFrame, start: pd.Timestamp | None = None) -> pd.DataFrame:
    """Hour-of-day profile of the schedule: mean MW, share of hours full, zero, out."""
    cols = ["hour", "flow_mw", "p_full", "p_zero", "p_out"]
    if hourly.empty:
        return pd.DataFrame(columns=cols)
    h = hourly if start is None else hourly[hourly["interval_start"] >= start]
    h = h.assign(hour=h["interval_start"].dt.hour)
    out = (
        h.groupby("hour")
        .agg(
            flow_mw=("flow_mw", "mean"),
            p_full=("state", lambda s: float((s == "full").mean())),
            p_zero=("flow_mw", lambda s: float((s < ZERO_MW).mean())),
            p_out=("state", lambda s: float((s == "out").mean())),
        )
        .reset_index()
    )
    return out[cols]


# -- 2. Zone J around it ------------------------------------------------------------------------
def zone_j_panel(
    store: Store, start: str, end: str, chpe: pd.DataFrame | None = None
) -> pd.DataFrame:
    """Hourly Zone J prices and components, the spreads over G and A, loads, and the line's state.

    Rows before the line existed carry state "before" and NaN flow. Zone G is HUD VL, Zone A is
    WEST; spreads are J minus the other zone, so the paired virtual (sell DA in J, buy DA in the
    other) earns spread_da - spread_rt.
    """
    lo, hi = C._bounds(start, end)
    df = store.query(
        """
        WITH p AS (
            SELECT d.interval_start, d.node_name AS zone, d.lmp AS da, r.lmp AS rt,
                   d.energy AS energy_da, d.congestion AS cong_da, d.loss AS loss_da,
                   r.energy AS energy_rt, r.congestion AS cong_rt, r.loss AS loss_rt
            FROM lmp_da_hourly d JOIN lmp_rt_hourly r USING (interval_start, node_id)
            WHERE d.interval_start >= ? AND d.interval_start < ?
              AND d.node_name IN ('N.Y.C.', 'HUD VL', 'WEST')
        ), j AS (SELECT * FROM p WHERE zone = 'N.Y.C.'),
        g AS (SELECT interval_start, da AS g_da, rt AS g_rt FROM p WHERE zone = 'HUD VL'),
        a AS (SELECT interval_start, da AS a_da, rt AS a_rt FROM p WHERE zone = 'WEST'),
        l AS (
            SELECT interval_start,
                   max(CASE WHEN area = 'N.Y.C.' THEN load_mw END) AS nyc_load,
                   max(CASE WHEN area = 'NYISO' THEN load_mw END) AS ny_load
            FROM load_actual_hourly WHERE interval_start >= ? AND interval_start < ? GROUP BY 1
        )
        SELECT j.interval_start, j.da, j.rt, j.energy_da, j.cong_da, j.loss_da,
               j.energy_rt, j.cong_rt, j.loss_rt, g.g_da, g.g_rt, a.a_da, a.a_rt,
               l.nyc_load, l.ny_load
        FROM j LEFT JOIN g USING (interval_start) LEFT JOIN a USING (interval_start)
        LEFT JOIN l USING (interval_start)
        ORDER BY j.interval_start
        """,
        [lo, hi, lo, hi],
    )
    df["interval_start"] = C._local(df["interval_start"])
    df["dart"] = df["da"] - df["rt"]
    df["jg_da"] = df["da"] - df["g_da"]
    df["jg_rt"] = df["rt"] - df["g_rt"]
    df["ja_da"] = df["da"] - df["a_da"]
    df["ja_rt"] = df["rt"] - df["a_rt"]
    df["month"] = _month_start(df["interval_start"])
    df["hour"] = df["interval_start"].dt.hour
    df["day"] = df["interval_start"].dt.tz_localize(None).dt.normalize()
    df["load_bin"] = pd.cut(df["nyc_load"], LOAD_BINS, labels=LOAD_LABELS)
    df["evening"] = df["hour"].between(*EVENING)
    if chpe is None:
        chpe = chpe_hourly(store, start, end)
    if chpe.empty:
        df["chpe_mw"] = np.nan
        df["chpe_limit_mw"] = np.nan
        df["state"] = "before"
    else:
        c = chpe.rename(columns={"flow_mw": "chpe_mw", "limit_mw": "chpe_limit_mw"})
        df = df.merge(
            c[["interval_start", "chpe_mw", "chpe_limit_mw", "state"]],
            on="interval_start",
            how="left",
        )
        df["state"] = df["state"].fillna("before")
    df["window"] = ""
    return df


def label_windows(panel: pd.DataFrame, w: Windows) -> pd.DataFrame:
    """Mark the same-months-before rows 'before' and the after rows 'after'; else ''."""
    ts = panel["interval_start"]
    panel["window"] = ""
    b0, b1 = w.same_months_before
    panel.loc[(ts >= b0) & (ts < b1), "window"] = "before"
    panel.loc[(ts >= w.start) & (ts < w.end), "window"] = "after"
    return panel


def _agg(g: pd.DataFrame) -> pd.Series:
    n = len(g)
    return pd.Series(
        {
            "hours": n,
            "chpe_mw": g["chpe_mw"].mean(),
            "nyc_load": g["nyc_load"].mean(),
            "j_da": g["da"].mean(),
            "j_rt": g["rt"].mean(),
            "dart": g["dart"].mean(),
            "cong_da": g["cong_da"].mean(),
            "cong_rt": g["cong_rt"].mean(),
            "cong_rt_median": g["cong_rt"].median(),
            "p_cong_rt_spike": float((g["cong_rt"] > SPIKE).mean()) if n else np.nan,
            "jg_da": g["jg_da"].mean(),
            "jg_rt": g["jg_rt"].mean(),
            "jg_rt_median": g["jg_rt"].median(),
            "ja_da": g["ja_da"].mean(),
            "ja_rt": g["ja_rt"].mean(),
        }
    )


def monthly_table(panel: pd.DataFrame) -> pd.DataFrame:
    """One row per month: the line, the loads, Zone J's components and the two spreads."""
    if panel.empty:
        return pd.DataFrame(columns=["month", *AGG_COLUMNS])
    rows = []
    for month, g in panel.groupby("month", sort=True):
        r = _agg(g)
        r["month"] = month
        r["chpe_cf"] = r["chpe_mw"] / CAPACITY_MW
        r["hours_full"] = int((g["state"] == "full").sum())
        r["hours_out"] = int((g["state"] == "out").sum())
        r["ny_peak"] = g["ny_load"].max()
        r["nyc_peak"] = g["nyc_load"].max()
        r["hours_cong_rt_spike"] = int((g["cong_rt"] > SPIKE).sum())
        rows.append(r)
    out = pd.DataFrame(rows)
    front = ["month", "hours", "chpe_mw", "chpe_cf", "hours_full", "hours_out"]
    rest = [c for c in out.columns if c not in front]
    return out[front + rest].reset_index(drop=True)


def period_table(
    panel: pd.DataFrame, w: Windows, outages: pd.DataFrame | None = None
) -> pd.DataFrame:
    """The before-and-after cuts the note argues from, one row each."""
    ts = panel["interval_start"]

    def between(lo, hi):
        return (ts >= lo) & (ts < hi)

    cuts: list[tuple[str, pd.Series]] = [
        (f"twelve months before, {_span(*w.twelve_before)}", between(*w.twelve_before)),
        (f"same months before, {_span(*w.same_months_before)}", between(*w.same_months_before)),
        (f"after, {_span(*w.after)}", between(*w.after)),
    ]
    after = between(*w.after)
    major = None
    if outages is not None and not outages.empty:
        major = outages.sort_values("hours", ascending=False).iloc[0]
    if major is not None and major["hours"] >= 7 * 24:
        o0, o1 = major["start"], major["end"]
        out_mask = between(o0, o1)
        cuts.append((f"after, excluding the outage {_days(o0, o1)}", after & ~out_mask))
        cuts.append((f"outage, {_days(o0, o1)}", out_mask))
        y0, y1 = o0 - pd.DateOffset(years=1), o1 - pd.DateOffset(years=1)
        cuts.append((f"same days before, {_days(y0, y1)}", between(y0, y1)))
    cuts.append(("after, line at full output", after & (panel["state"] == "full")))
    cuts.append(("after, limit posted and line idle", after & (panel["state"] == "idle")))
    rows = []
    for name, mask in cuts:
        r = _agg(panel[mask])
        r["period"] = name
        rows.append(r)
    out = pd.DataFrame(rows)
    return out[["period", *AGG_COLUMNS]]


def load_matched(panel: pd.DataFrame, hours: tuple[int, int] | None = None) -> pd.DataFrame:
    """Before (same months) against after, at the same city load; optionally one hour range."""
    d = panel[panel["window"].isin(["before", "after"])]
    if hours is not None:
        d = d[d["hour"].between(*hours)]
    if d.empty:
        return pd.DataFrame(columns=["load_bin", "window", *AGG_COLUMNS])
    out = (
        d.groupby(["load_bin", "window"], observed=True)
        .apply(_agg, include_groups=False)
        .reset_index()
    )
    out["load_bin"] = out["load_bin"].astype(str)
    out["window"] = pd.Categorical(out["window"], ["before", "after"], ordered=True)
    return out.sort_values(["load_bin", "window"]).reset_index(drop=True)


def by_state(panel: pd.DataFrame, by_load: bool = False) -> pd.DataFrame:
    """After-window hours by the line's state (and city load bin). Not a control group: HQ
    schedules the line into the hours it expects to be expensive."""
    d = panel[panel["window"] == "after"]
    keys = ["load_bin", "state"] if by_load else ["state"]
    if d.empty:
        return pd.DataFrame(columns=[*keys, *AGG_COLUMNS])
    out = d.groupby(keys, observed=True).apply(_agg, include_groups=False).reset_index()
    out["state"] = pd.Categorical(out["state"], STATES, ordered=True)
    if by_load:
        out["load_bin"] = out["load_bin"].astype(str)
    return out.sort_values(keys).reset_index(drop=True)


def hour_profile(panel: pd.DataFrame) -> pd.DataFrame:
    """Hour of day: Zone J congestion and the city premium before and after, and the schedule."""
    d = panel[panel["window"].isin(["before", "after"])]
    cols = ["hour"]
    if d.empty:
        return pd.DataFrame(columns=cols)
    g = d.groupby(["hour", "window"]).agg(
        cong_rt=("cong_rt", "mean"),
        cong_da=("cong_da", "mean"),
        jg_rt=("jg_rt", "mean"),
        jg_da=("jg_da", "mean"),
        ja_rt=("ja_rt", "mean"),
        hours=("rt", "size"),
    )
    wide = g.unstack("window")
    wide.columns = [f"{a}_{b}" for a, b in wide.columns]
    after = d[d["window"] == "after"]
    wide["chpe_mw"] = after.groupby("hour")["chpe_mw"].mean()
    wide["p_full"] = after.groupby("hour")["state"].apply(lambda s: float((s == "full").mean()))
    return wide.reset_index()


# -- 3. Interfaces, constraints, the market -----------------------------------------------------
def interfaces_monthly(store: Store, start: str, end: str) -> pd.DataFrame:
    """Monthly flow, limit and utilisation for the three paths into the city and CHPE."""
    h = C.interface_hourly(store, start, end, (*CITY_INTERFACES, CHPE))
    return C.interface_monthly(h)


def hq_round_trip(store: Store, start: str, end: str) -> pd.DataFrame:
    """By hour of day: the Chateauguay schedule, CHPE, and their sum (positive into New York)."""
    h = C.interface_hourly(store, start, end, (HQ_NY, CHPE))
    cols = ["hour", "hq_ny_mw", "chpe_mw", "net_mw"]
    if h.empty:
        return pd.DataFrame(columns=cols)
    h = h.assign(hour=h["interval_start"].dt.hour)
    piv = h.pivot_table(index="hour", columns="interface", values="flow_mw", aggfunc="mean")
    out = pd.DataFrame(
        {
            "hq_ny_mw": piv.get(HQ_NY, pd.Series(np.nan, index=piv.index)),
            "chpe_mw": piv.get(CHPE, pd.Series(np.nan, index=piv.index)),
        }
    )
    out["net_mw"] = out["hq_ny_mw"].fillna(0) + out["chpe_mw"].fillna(0)
    return out.reset_index()[cols]


def binding_monthly(store: Store, start: str, end: str) -> pd.DataFrame:
    """Facility-hours binding per month by corridor group, day-ahead and real-time."""
    frames = []
    for market in ("da", "rt"):
        bm = C.binding_by_month(store, start, end, market)
        bm.insert(1, "market", market)
        frames.append(bm)
    return pd.concat(frames, ignore_index=True)


def facility_monthly(store: Store, start: str, end: str, like: str, market: str) -> pd.DataFrame:
    """Hours one facility pattern bound per month, with its mean |shadow price|."""
    bm = C.binding_by_month(store, start, end, market, facility_like=like)
    return bm.groupby("month", as_index=False).agg(
        hours=("hours", "sum"), mean_abs_sp=("mean_abs_sp", "mean")
    )


def facility_shift(
    store: Store,
    before: tuple[pd.Timestamp, pd.Timestamp],
    after: tuple[pd.Timestamp, pd.Timestamp],
    market: str = "da",
    groups: tuple[str, ...] = ("New York City", "Dunwoodie-Sprain Brook 345 kV"),
    n: int = 12,
) -> pd.DataFrame:
    """Which facilities bound in the window before against the window after, by hours and $."""

    def one(lo, hi):
        bs = C.binding_summary(store, str(lo.date()), str(hi.date()), market)
        return bs[["facility", "group", "hours", "sum_abs_sp"]]

    b, a = one(*before), one(*after)
    m = b.merge(a, on=["facility", "group"], how="outer", suffixes=("_before", "_after"))
    for c in ("hours_before", "hours_after", "sum_abs_sp_before", "sum_abs_sp_after"):
        m[c] = m[c].fillna(0.0)
    if groups:
        m = m[m["group"].isin(groups)]
    m["hours_change"] = m["hours_after"] - m["hours_before"]
    m = m.assign(_tot=m["hours_before"] + m["hours_after"]).sort_values("_tot", ascending=False)
    return m.drop(columns="_tot").head(n).reset_index(drop=True)


def virtuals_monthly(store: Store, start: str, end: str, zone: str = "N.Y.C.") -> pd.DataFrame:
    """Scheduled virtual load and supply in one zone by month (P-59 zonal bid load)."""
    lo, hi = C._bounds(start, end)
    df = store.query(
        """
        SELECT interval_start, virtual_load_mw AS vl_mw, virtual_supply_mw AS vs_mw,
               bid_load_mw
        FROM virtual_zonal_hourly
        WHERE area = ? AND interval_start >= ? AND interval_start < ?
        """,
        [zone, lo, hi],
    )
    cols = ["month", "hours", "vl_mw", "vs_mw", "net_vs_mw", "bid_load_mw"]
    if df.empty:
        return pd.DataFrame(columns=cols)
    df["month"] = _month_start(C._local(df["interval_start"]))
    out = df.groupby("month", as_index=False).agg(
        hours=("vl_mw", "size"),
        vl_mw=("vl_mw", "mean"),
        vs_mw=("vs_mw", "mean"),
        bid_load_mw=("bid_load_mw", "mean"),
    )
    out["net_vs_mw"] = out["vs_mw"] - out["vl_mw"]
    return out[cols]


# -- figures --------------------------------------------------------------------------------------
def _style():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update(
        {"figure.dpi": 150, "axes.spines.top": False, "axes.spines.right": False, "font.size": 9}
    )
    return plt


def figure_line(
    daily: pd.DataFrame,
    outages: pd.DataFrame,
    round_trip: pd.DataFrame,
    out_dir: Path,
    since: str = "2026-04-15",
) -> Path:
    plt = _style()
    fig, axes = plt.subplots(2, 1, figsize=(12, 7.5))
    ax = axes[0]
    d = daily[daily["day"] >= pd.Timestamp(since)]
    if not d.empty:
        ax.fill_between(d["day"], 0, d["flow_mw"], step="mid", color="tab:blue", alpha=0.7)
        ax.plot(d["day"], d["flow_mw"], color="tab:blue", lw=0.6, drawstyle="steps-mid")
        ax.plot(
            d["day"],
            d["limit_mw"],
            color="black",
            lw=1.0,
            ls="--",
            drawstyle="steps-mid",
            label="posted import limit, daily mean",
        )
        ax.plot(
            d["day"],
            d["flow_max"],
            color="tab:red",
            lw=0.8,
            alpha=0.8,
            label="best hour of the day",
        )
    for _, o in outages.iterrows():
        ax.axvspan(
            o["start"].tz_localize(None), o["end"].tz_localize(None), color="tab:red", alpha=0.12
        )
    ax.axhline(CAPACITY_MW, color="grey", lw=0.6)
    ax.set_ylabel("MW")
    ax.set_ylim(0, 1350)
    ax.legend(fontsize=7, loc="upper left")
    ax.set_title(
        "CHPE: daily mean scheduled flow (blue) against the posted limit; "
        "shaded = limit zero for a day or more after first full output"
    )
    ax = axes[1]
    if not round_trip.empty:
        x = round_trip["hour"]
        ax.bar(x, round_trip["chpe_mw"], color="tab:blue", width=0.8, label="CHPE into Zone J")
        ax.bar(
            x,
            round_trip["hq_ny_mw"],
            color="tab:orange",
            width=0.8,
            label="HQ - NY tie (negative = New York exporting to Québec)",
        )
        ax.plot(x, round_trip["net_mw"], color="black", lw=1.4, marker=".", label="net with HQ")
        ax.set_xticks(range(0, 24, 3))
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xlabel("hour beginning (ET)")
    ax.set_ylabel("MW, mean by hour")
    ax.legend(fontsize=7, loc="upper left")
    ax.set_title(
        "Hydro-Québec's round trip, May to November 2026: the city gets the evening, "
        "upstate sends the night back"
    )
    p = out_dir / "C1-chpe-flow-limit-round-trip.png"
    fig.savefig(p, bbox_inches="tight")
    plt.close(fig)
    return p


def figure_zone_j(mt: pd.DataFrame, w: Windows, out_dir: Path) -> Path:
    plt = _style()
    fig, axes = plt.subplots(3, 1, figsize=(12, 9.5), sharex=True)
    m = mt.set_index("month")
    off = pd.Timedelta(days=6)
    ax = axes[0]
    ax.bar(m.index - off, m["cong_da"], width=11, color="tab:blue", label="day-ahead")
    ax.bar(m.index + off, m["cong_rt"], width=11, color="tab:red", label="real-time")
    ax.axhline(0, color="black", lw=0.8)
    ax.set_ylabel("USD/MWh")
    ax.set_title("Zone J congestion component, monthly mean")
    ax.legend(fontsize=7, loc="upper left")
    ax2 = ax.twinx()
    cf = m["chpe_cf"].dropna()
    ax2.plot(cf.index, cf, color="black", lw=1.2, marker="o", ms=3, label="CHPE capacity factor")
    ax2.set_ylim(0, 1)
    ax2.set_ylabel("capacity factor")
    ax2.spines["right"].set_visible(True)
    ax2.legend(fontsize=7, loc="upper right")
    for ax, da, rt, title in (
        (axes[1], "jg_da", "jg_rt", "City premium: N.Y.C. minus HUD VL (Zone J - G), monthly mean"),
        (
            axes[2],
            "ja_da",
            "ja_rt",
            "Upstate-downstate basis: N.Y.C. minus WEST (J - A), monthly mean",
        ),
    ):
        ax.plot(m.index, m[da], color="tab:blue", marker=".", label="day-ahead")
        ax.plot(m.index, m[rt], color="tab:red", marker=".", label="real-time")
        ax.axhline(0, color="black", lw=0.8)
        ax.set_ylabel("USD/MWh")
        ax.set_title(title)
        ax.legend(fontsize=7, loc="upper left")
    for ax in axes:
        ax.axvline(w.start.tz_localize(None), color="grey", lw=1.0, ls=":")
    axes[2].annotate(
        " first hour at 1,250 MW",
        (w.start.tz_localize(None), axes[2].get_ylim()[1] * 0.9),
        fontsize=7,
        color="grey",
        ha="left",
    )
    p = out_dir / "C2-zone-j-monthly.png"
    fig.savefig(p, bbox_inches="tight")
    plt.close(fig)
    return p


def figure_hours(hp: pd.DataFrame, out_dir: Path) -> Path:
    plt = _style()
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
    x = hp["hour"]
    for ax, col, title in (
        (axes[0], "cong_rt", "Zone J real-time congestion component by hour"),
        (axes[1], "jg_rt", "City premium J - G in real time by hour"),
    ):
        ax.plot(x, hp.get(f"{col}_before"), color="tab:grey", lw=1.6, label="May - Nov 2025")
        ax.plot(x, hp.get(f"{col}_after"), color="tab:red", lw=1.6, label="May - Nov 2026")
        ax.axhline(0, color="black", lw=0.8)
        ax.set_ylabel("USD/MWh")
        ax.set_xlabel("hour beginning (ET)")
        ax.set_xticks(range(0, 24, 3))
        ax.set_title(title)
        ax.legend(fontsize=7, loc="upper left")
        ax2 = ax.twinx()
        ax2.bar(x, hp["chpe_mw"], color="tab:blue", alpha=0.25, width=0.8, label="CHPE mean MW")
        ax2.set_ylim(0, 1250)
        ax2.set_ylabel("CHPE MW, mean 2026")
        ax2.spines["right"].set_visible(True)
        ax2.legend(fontsize=7, loc="upper right")
    fig.suptitle(
        "The line is scheduled into the 15:00-21:00 block; the congestion peak moved earlier",
        y=1.02,
    )
    p = out_dir / "C3-hour-of-day.png"
    fig.savefig(p, bbox_inches="tight")
    plt.close(fig)
    return p


def figure_load_matched(lm: pd.DataFrame, out_dir: Path) -> Path:
    plt = _style()
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2))
    bins = [b for b in LOAD_LABELS if b in set(lm["load_bin"])]
    idx = np.arange(len(bins))
    wdt = 0.38
    for ax, col, title in (
        (axes[0], "cong_rt", "Zone J RT congestion"),
        (axes[1], "jg_rt", "J - G in real time"),
        (axes[2], "ja_rt", "J - A in real time"),
    ):
        for k, (win, color) in enumerate((("before", "tab:grey"), ("after", "tab:red"))):
            s = lm[lm["window"] == win].set_index("load_bin").reindex(bins)
            ax.bar(idx + (k - 0.5) * wdt, s[col], wdt, color=color, label=f"{win}")
            for i, (v, h) in enumerate(zip(s[col], s["hours"])):
                if pd.notna(v):
                    ax.text(
                        idx[i] + (k - 0.5) * wdt,
                        v,
                        f"{int(h)}h",
                        ha="center",
                        va="bottom",
                        fontsize=6,
                    )
        ax.set_xticks(idx)
        ax.set_xticklabels([b.replace(",000", "k") for b in bins], fontsize=7)
        ax.set_xlabel("N.Y.C. load, MW")
        ax.axhline(0, color="black", lw=0.8)
        ax.set_title(f"{title}, mean USD/MWh")
        ax.legend(fontsize=7, loc="upper left")
    fig.suptitle("May - Nov 2025 against May - Nov 2026 at the same city load", y=1.02)
    p = out_dir / "C4-load-matched.png"
    fig.savefig(p, bbox_inches="tight")
    plt.close(fig)
    return p


def figure_binding(bm: pd.DataFrame, astoria: pd.DataFrame, w: Windows, out_dir: Path) -> Path:
    plt = _style()
    fig, axes = plt.subplots(2, 1, figsize=(12, 7), sharex=True)
    for ax, market in zip(axes, ("da", "rt")):
        d = bm[bm["market"] == market]
        piv = d.pivot_table(index="month", columns="group", values="hours", aggfunc="sum").fillna(0)
        for group, color in (
            ("New York City", "tab:red"),
            ("Dunwoodie-Sprain Brook 345 kV", "tab:purple"),
            ("Lower Hudson Valley", "tab:green"),
            ("Central East", "tab:blue"),
        ):
            if group in piv.columns:
                ax.plot(piv.index, piv[group], color=color, marker=".", lw=1.4, label=group)
        if market == "da" and not astoria.empty:
            ax.bar(
                astoria["month"],
                astoria["hours"],
                width=20,
                color="tab:orange",
                alpha=0.5,
                label="of which Astoria Annex - Astoria East 138 kV",
            )
        ax.axvline(w.start.tz_localize(None), color="grey", lw=1.0, ls=":")
        ax.set_ylabel("facility-hours binding")
        ax.set_title(f"Constraints binding by month, {market.upper()}, by corridor group")
        ax.legend(fontsize=7, ncol=3, loc="upper right")
    p = out_dir / "C5-binding-by-group.png"
    fig.savefig(p, bbox_inches="tight")
    plt.close(fig)
    return p


# -- orchestration -----------------------------------------------------------------------------
def run(store: Store, start: str, end: str, out_dir: Path) -> dict:
    """Compute every table for note C, write them as C-*.csv and five figures, return them."""
    out_dir.mkdir(parents=True, exist_ok=True)
    w = Windows(CHPE_START, pd.Timestamp(end, tz=TZ))
    hourly = chpe_hourly(store, start, end)
    res: dict = {
        "windows": w,
        "chpe_hourly": hourly,
        "chpe_monthly": chpe_monthly(hourly),
        "chpe_daily": chpe_daily(hourly),
        "outages": outage_windows(hourly),
        "chpe_by_hour": chpe_by_hour(hourly, w.start),
    }
    panel = label_windows(zone_j_panel(store, start, end, hourly), w)
    res["panel"] = panel
    res["monthly"] = monthly_table(panel)
    res["periods"] = period_table(panel, w, res["outages"])
    res["load_matched"] = load_matched(panel)
    res["load_matched_evening"] = load_matched(panel, EVENING)
    res["by_state"] = by_state(panel)
    res["by_state_load"] = by_state(panel, by_load=True)
    res["hour_profile"] = hour_profile(panel)
    res["interfaces_monthly"] = interfaces_monthly(store, start, end)
    res["hq_round_trip"] = hq_round_trip(store, str(w.start.date()), end)
    res["binding_monthly"] = binding_monthly(store, start, end)
    res["astoria_annex"] = facility_monthly(store, start, end, "ASTANNEX 138%", "da")
    res["facility_shift_da"] = facility_shift(store, w.same_months_before, w.after, "da")
    res["facility_shift_rt"] = facility_shift(store, w.same_months_before, w.after, "rt")
    res["virtuals_monthly"] = virtuals_monthly(store, start, end)
    files = {
        "chpe_monthly": "C-chpe-monthly.csv",
        "chpe_daily": "C-chpe-daily.csv",
        "outages": "C-outages.csv",
        "chpe_by_hour": "C-chpe-by-hour.csv",
        "monthly": "C-zone-j-monthly.csv",
        "periods": "C-periods.csv",
        "load_matched": "C-load-matched.csv",
        "load_matched_evening": "C-load-matched-evening.csv",
        "by_state": "C-by-state.csv",
        "by_state_load": "C-by-state-load.csv",
        "hour_profile": "C-hour-profile.csv",
        "interfaces_monthly": "C-interfaces-monthly.csv",
        "hq_round_trip": "C-hq-round-trip.csv",
        "binding_monthly": "C-binding-monthly.csv",
        "astoria_annex": "C-astoria-annex-monthly.csv",
        "facility_shift_da": "C-facility-shift-da.csv",
        "facility_shift_rt": "C-facility-shift-rt.csv",
        "virtuals_monthly": "C-virtuals-zone-j-monthly.csv",
    }
    for key, name in files.items():
        res[key].to_csv(out_dir / name, index=False)
    res["figures"] = [
        figure_line(res["chpe_daily"], res["outages"], res["hq_round_trip"], out_dir),
        figure_zone_j(res["monthly"], w, out_dir),
        figure_hours(res["hour_profile"], out_dir),
        figure_load_matched(res["load_matched"], out_dir),
        figure_binding(res["binding_monthly"], res["astoria_annex"], w, out_dir),
    ]
    return res
