"""Week 4: fundamentals and congestion.

Zonal LBMP = energy + congestion + loss. gridstatus already flips NYISO's congestion sign, so an
import-constrained zone (New York City in a tight hour) carries a positive congestion component.
Energy is the same at every zone within an hour (the data agrees to the cent), so any spread
between two zones is congestion plus loss, and a zone-to-zone virtual pair settles on the
DA-to-RT change in that spread.

Shadow prices are used in absolute value. NYISO signs the "constraint cost" in its limiting-
constraint files by the direction of the constrained flow on the monitored element, so a negative
value is still a binding constraint.

The limiting-constraint files name facilities (lines and transformers), not interfaces. The flows
file names interfaces. FACILITY_GROUPS maps the facilities that bind most often onto the regions
and corridors a trader talks about; anything unmatched is "Upstate".
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from nyiso_desk import clock
from nyiso_desk.config import TZ
from nyiso_desk.research.dart import ZONE_ORDER, load_dart
from nyiso_desk.store import Store

# NYISO interface name in the flows file -> short label.
INTERFACES: dict[str, str] = {
    "CENTRAL EAST - VC": "Central East",
    "SPR/DUN-SOUTH": "Dunwoodie South",
    "UPNY CONED": "UPNY-ConEd",
    "TOTAL EAST": "Total East",
    "MOSES SOUTH": "Moses South",
    "DYSINGER EAST": "Dysinger East",
    "SCH - HQ_CHPE": "CHPE",
    "SCH - PJ - NY": "PJM-NY",
    "SCH - NE - NY": "NE-NY",
    "SCH - HQ - NY": "HQ-NY",
}
KEY_INTERFACES = ("CENTRAL EAST - VC", "SPR/DUN-SOUTH", "UPNY CONED", "SCH - HQ_CHPE")
NO_LIMIT = 9000.0  # NYISO writes +/-9999 in a direction that carries no limit

# Ordered: the first group whose token appears in the facility name wins.
FACILITY_GROUPS: list[tuple[str, tuple[str, ...]]] = [
    ("Central East", ("CENTRAL EAST",)),
    (
        "External schedules",
        ("SCH - ", "ACTIVE DNI", "MOSES SOUTH", "DYSINGER EAST", "WEST CENTRAL"),
    ),
    (
        "Dunwoodie-Sprain Brook 345 kV",
        (
            "SPR/DUN",
            "DUNWODIE",
            "SPRNBRK",
            "MOTTHAVN",
            "W49TH_ST",
            "EGRDNCTR",
            "UNIONHBS",
            "UPNY CONED",
        ),
    ),
    (
        "New York City",
        (
            "FRESHKLS",
            "WILLWBRK",
            "GREENWD",
            "VERNON",
            "RAINEY",
            "E179THST",
            "HELLGATE",
            "ASTANNEX",
            "ASTORIA",
            "GOETHALS",
            "GOWANUS",
            "FOXHILLS",
            "FARRAGUT",
            "HUDS_AVE",
            "SHERMCRK",
            "E13THSTA",
            "ACADEMY",
            "COREYAV",
        ),
    ),
    (
        "Long Island",
        (
            "ELWOOD",
            "PULASKLI",
            "LAKSUCSS",
            "SHORE_RD",
            "BRENTWOD",
            "PILGRIM",
            "HAUPPAUG",
            "NRTHPORT",
            "NEWBRDGE",
            "STEWRTAV",
            "BARRETT",
            "FREEPORT",
            "VALLYSTR",
            "GLENWOOD",
            "HOLBROOK",
            "RUILAND",
            "SYOSSET",
            "RIVRHEAD",
            "WILDWOOD",
            "SHOREHAM",
            "DUFFYAV",
            "PORTJEFF",
        ),
    ),
    (
        "Lower Hudson Valley",
        (
            "BUCHAN",
            "LOVETT",
            "CRICKVLY",
            "PLSNTVL",
            "VNWAGNER",
            "LEEDS",
            "CHESTROR",
            "SHOEMAKR",
            "ROCKTAVN",
            "ROSETON",
            "FISHKILL",
            "KNICKERB",
            "NEWSCTLD",
            "ATHENS",
            "HURLEY",
            "MILLWOOD",
            "EASTVIEW",
            "COOPERSC",
            "SUGARLF",
        ),
    ),
]
GROUP_ORDER = [g for g, _ in FACILITY_GROUPS] + ["Upstate"]


def classify_facility(name: str) -> str:
    """Map a limiting-constraint facility name onto a corridor or region."""
    for group, tokens in FACILITY_GROUPS:
        if any(tok in name for tok in tokens):
            return group
    return "Upstate"


def _utc(ts: str | date, tz: str = TZ) -> pd.Timestamp:
    return pd.Timestamp(ts, tz=tz).tz_convert("UTC")


def _bounds(start: str, end: str) -> tuple[pd.Timestamp, pd.Timestamp]:
    return _utc(start), _utc(end)


def _local(s: pd.Series) -> pd.Series:
    return pd.to_datetime(s, utc=True).dt.tz_convert(TZ)


# -- 1. Price decomposition ---------------------------------------------------------------------
def load_components(store: Store, start: str, end: str) -> pd.DataFrame:
    """Hourly DA and RT prices with their three components, one row per zone-hour."""
    return load_dart(store, start, end)


def components_by_zone_year(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby(["zone", "year"])
    out = g.agg(
        hours=("da", "size"),
        da=("da", "mean"),
        energy_da=("energy_da", "mean"),
        cong_da=("cong_da", "mean"),
        loss_da=("loss_da", "mean"),
        rt=("rt", "mean"),
        energy_rt=("energy_rt", "mean"),
        cong_rt=("cong_rt", "mean"),
        loss_rt=("loss_rt", "mean"),
        cong_rt_sd=("cong_rt", "std"),
        cong_rt_p99=("cong_rt", lambda s: s.quantile(0.99)),
        cong_rt_p01=("cong_rt", lambda s: s.quantile(0.01)),
    ).reset_index()
    out["zone"] = pd.Categorical(out["zone"], ZONE_ORDER, ordered=True)
    return out.sort_values(["year", "zone"]).reset_index(drop=True)


def pair_spread(df: pd.DataFrame, hi: str, lo: str) -> pd.DataFrame:
    """Hourly spread hi - lo in DA and RT, split into congestion and loss. energy cancels."""
    cols = ["da", "rt", "cong_da", "cong_rt", "loss_da", "loss_rt"]
    h = df[df["zone"] == hi].set_index("interval_start")[cols]
    lo_ = df[df["zone"] == lo].set_index("interval_start")[cols]
    sp = (h - lo_).dropna()
    sp.columns = [
        "spread_da",
        "spread_rt",
        "cong_da",
        "cong_rt",
        "loss_da",
        "loss_rt",
    ]
    sp["dart"] = sp["spread_da"] - sp["spread_rt"]  # P&L of selling DA at hi, buying DA at lo
    sp = sp.reset_index()
    sp["year"] = sp["interval_start"].dt.year
    sp["month"] = sp["interval_start"].dt.month
    sp["hour"] = sp["interval_start"].dt.hour
    sp["day"] = sp["interval_start"].dt.date
    sp["pair"] = f"{hi} - {lo}"
    return sp


def spread_summary(sp: pd.DataFrame) -> pd.DataFrame:
    """By year: mean spread in DA and RT, congestion share, tails, and the paired-virtual P&L."""
    g = sp.groupby(["pair", "year"])
    out = g.agg(
        hours=("spread_da", "size"),
        spread_da=("spread_da", "mean"),
        spread_rt=("spread_rt", "mean"),
        cong_da=("cong_da", "mean"),
        loss_da=("loss_da", "mean"),
        cong_rt=("cong_rt", "mean"),
        loss_rt=("loss_rt", "mean"),
        spread_rt_sd=("spread_rt", "std"),
        spread_rt_p01=("spread_rt", lambda s: s.quantile(0.01)),
        spread_rt_p99=("spread_rt", lambda s: s.quantile(0.99)),
        spread_rt_max=("spread_rt", "max"),
        dart_mean=("dart", "mean"),
        dart_median=("dart", "median"),
        p_da_gt_rt=("dart", lambda s: (s > 0).mean()),
    ).reset_index()
    out["cong_share_da"] = out["cong_da"] / out["spread_da"]
    out["cong_share_rt"] = out["cong_rt"] / out["spread_rt"]
    return out


def top_spread_days(
    sp: pd.DataFrame, year: int, market: str = "rt", n: int = 3, largest: bool = True
) -> pd.DataFrame:
    """Days ranked by the daily mean spread in one market, with the other market alongside."""
    col = f"spread_{market}"
    y = sp[sp["year"] == year]
    d = (
        y.groupby("day")
        .agg(
            hours=(col, "size"),
            spread_rt=("spread_rt", "mean"),
            spread_da=("spread_da", "mean"),
            cong_rt=("cong_rt", "mean"),
            cong_da=("cong_da", "mean"),
            max_hour_spread=(col, "max" if largest else "min"),
        )
        .reset_index()
    )
    idx = y.groupby("day")[col].idxmax() if largest else y.groupby("day")[col].idxmin()
    at = y.loc[idx.values, ["day", "interval_start"]].rename(columns={"interval_start": "max_at"})
    d = d.merge(at, on="day")
    d["max_at"] = d["max_at"].dt.strftime("%H:%M")
    d = d.sort_values(col, ascending=not largest).head(n)
    return d[
        [
            "day",
            "spread_rt",
            "spread_da",
            "cong_rt",
            "cong_da",
            "max_hour_spread",
            "max_at",
            "hours",
        ]
    ]


# -- 2. Binding constraints -----------------------------------------------------------------------
def _constraint_table(market: str) -> tuple[str, float]:
    if market == "da":
        return "constraints_da_hourly", 1.0
    if market == "rt":
        return "constraints_rt_5min", 1 / 12
    raise ValueError("market must be 'da' or 'rt'")


def binding_summary(store: Store, start: str, end: str, market: str = "da") -> pd.DataFrame:
    """One row per facility: hours binding, mean and summed |shadow price|, first and last day."""
    table, hours_per_row = _constraint_table(market)
    lo, hi = _bounds(start, end)
    df = store.query(
        f"""
        SELECT monitored_facility AS facility, count(*) AS n_rows,
               avg(abs(shadow_price)) AS mean_abs_sp, sum(abs(shadow_price)) AS sum_abs_sp_rows,
               max(abs(shadow_price)) AS max_abs_sp,
               min(interval_start) AS first_ts, max(interval_start) AS last_ts
        FROM {table} WHERE interval_start >= ? AND interval_start < ?
        GROUP BY 1
        """,
        [lo, hi],
    )
    if df.empty:
        return pd.DataFrame(
            columns=[
                "facility",
                "group",
                "hours",
                "mean_abs_sp",
                "sum_abs_sp",
                "max_abs_sp",
                "first",
                "last",
            ]
        )
    df["group"] = df["facility"].map(classify_facility)
    df["hours"] = df["n_rows"] * hours_per_row
    df["sum_abs_sp"] = df["sum_abs_sp_rows"] * hours_per_row  # $ per MW of relief, hour-weighted
    df["first"] = _local(df["first_ts"]).dt.date
    df["last"] = _local(df["last_ts"]).dt.date
    out = df[
        ["facility", "group", "hours", "mean_abs_sp", "sum_abs_sp", "max_abs_sp", "first", "last"]
    ]
    return out.sort_values("hours", ascending=False).reset_index(drop=True)


def binding_by_month(
    store: Store, start: str, end: str, market: str = "da", facility_like: str | None = None
) -> pd.DataFrame:
    """Hours binding per month, by facility group (or for one facility pattern)."""
    table, hours_per_row = _constraint_table(market)
    lo, hi = _bounds(start, end)
    where = "interval_start >= ? AND interval_start < ?"
    params: list = [lo, hi]
    if facility_like:
        where += " AND monitored_facility LIKE ?"
        params.append(facility_like)
    df = store.query(
        f"""
        SELECT monitored_facility AS facility, interval_start, abs(shadow_price) AS abs_sp
        FROM {table} WHERE {where}
        """,
        params,
    )
    if df.empty:
        return pd.DataFrame(columns=["month", "group", "hours", "mean_abs_sp"])
    df["group"] = df["facility"].map(classify_facility)
    local = _local(df["interval_start"]).dt.tz_localize(None)
    df["month"] = local.dt.to_period("M").dt.to_timestamp()
    out = (
        df.groupby(["month", "group"])
        .agg(n_rows=("abs_sp", "size"), mean_abs_sp=("abs_sp", "mean"))
        .reset_index()
    )
    out["hours"] = out["n_rows"] * hours_per_row
    return out[["month", "group", "hours", "mean_abs_sp"]]


def binding_hours(
    store: Store, start: str, end: str, facility_like: str, market: str
) -> pd.DataFrame:
    """Per hour-beginning: how many rows (DA: 0/1, RT: 0..12) a facility pattern bound."""
    table, _ = _constraint_table(market)
    lo, hi = _bounds(start, end)
    df = store.query(
        f"""
        SELECT time_bucket(INTERVAL 1 HOUR, interval_start) AS interval_start,
               count(*) AS n_rows, max(abs(shadow_price)) AS max_abs_sp
        FROM {table}
        WHERE interval_start >= ? AND interval_start < ? AND monitored_facility LIKE ?
        GROUP BY 1
        """,
        [lo, hi, facility_like],
    )
    df["interval_start"] = _local(df["interval_start"])
    return df


def spread_by_binding_state(
    sp: pd.DataFrame, da_hours: pd.DataFrame, rt_hours: pd.DataFrame, rt_min_rows: int = 6
) -> pd.DataFrame:
    """Mean spread and paired-virtual P&L conditional on whether a constraint bound in DA, RT.

    `da_hours` and `rt_hours` come from `binding_hours`. RT counts as binding when the facility
    appears in at least `rt_min_rows` of the hour's twelve 5-minute intervals.
    """
    d = sp.copy()
    d["bind_da"] = d["interval_start"].isin(set(da_hours["interval_start"]))
    rt_set = set(rt_hours.loc[rt_hours["n_rows"] >= rt_min_rows, "interval_start"])
    d["bind_rt"] = d["interval_start"].isin(rt_set)
    out = (
        d.groupby(["bind_da", "bind_rt"])
        .agg(
            hours=("dart", "size"),
            spread_da=("spread_da", "mean"),
            spread_rt=("spread_rt", "mean"),
            dart_mean=("dart", "mean"),
            dart_median=("dart", "median"),
            p_da_gt_rt=("dart", lambda s: (s > 0).mean()),
        )
        .reset_index()
    )
    out["share_of_hours"] = out["hours"] / out["hours"].sum()
    return out


# -- 3. Interface flows against limits ------------------------------------------------------------
def interface_hourly(
    store: Store, start: str, end: str, interfaces: tuple[str, ...] | None = None
) -> pd.DataFrame:
    """Hourly mean flow and limits per interface. +/-9999 means no limit and becomes NULL."""
    lo, hi = _bounds(start, end)
    names = list(interfaces or INTERFACES)
    placeholders = ",".join("?" for _ in names)
    df = store.query(
        f"""
        SELECT interface, time_bucket(INTERVAL 1 HOUR, interval_start) AS interval_start,
               avg(flow_mw) AS flow_mw,
               avg(CASE WHEN pos_limit_mw < {NO_LIMIT} THEN pos_limit_mw END) AS pos_limit_mw,
               avg(CASE WHEN neg_limit_mw > -{NO_LIMIT} THEN neg_limit_mw END) AS neg_limit_mw,
               count(*) AS n_intervals
        FROM interface_flows_5min
        WHERE interval_start >= ? AND interval_start < ? AND interface IN ({placeholders})
        GROUP BY 1, 2
        """,
        [lo, hi, *names],
    )
    if df.empty:
        return pd.DataFrame(
            columns=[
                "interface",
                "interval_start",
                "flow_mw",
                "pos_limit_mw",
                "neg_limit_mw",
                "n_intervals",
                "util",
                "label",
            ]
        )
    df["interval_start"] = _local(df["interval_start"])
    # Utilization in the direction the flow is going; NaN where that direction has no limit.
    pos = df["flow_mw"] / df["pos_limit_mw"]
    neg = df["flow_mw"] / df["neg_limit_mw"]
    df["util"] = pos.where(df["flow_mw"] >= 0, neg)
    df["label"] = df["interface"].map(INTERFACES).fillna(df["interface"])
    return df.sort_values(["interface", "interval_start"]).reset_index(drop=True)


def interface_monthly(hourly: pd.DataFrame) -> pd.DataFrame:
    if hourly.empty:
        return pd.DataFrame(
            columns=[
                "interface",
                "label",
                "month",
                "hours",
                "flow_mw",
                "pos_limit_mw",
                "util",
                "hours_ge95",
                "hours_ge99",
                "flow_max",
            ]
        )
    h = hourly.copy()
    h["month"] = h["interval_start"].dt.tz_localize(None).dt.to_period("M").dt.to_timestamp()
    out = (
        h.groupby(["interface", "label", "month"])
        .agg(
            hours=("flow_mw", "size"),
            flow_mw=("flow_mw", "mean"),
            pos_limit_mw=("pos_limit_mw", "mean"),
            util=("util", "mean"),
            hours_ge95=("util", lambda s: int((s >= 0.95).sum())),
            hours_ge99=("util", lambda s: int((s >= 0.99).sum())),
            flow_max=("flow_mw", "max"),
        )
        .reset_index()
    )
    return out


# -- 4. One day, narrated -------------------------------------------------------------------------
NARRATIVE_ZONES = ("WEST", "CENTRL", "CAPITL", "HUD VL", "N.Y.C.", "LONGIL")


def day_narrative(store: Store, day: str, zones: tuple[str, ...] = NARRATIVE_ZONES) -> dict:
    """Everything needed to tell the story of one operating day, as a dict of frames."""
    d = clock.parse_day(day)
    lo, hi = clock.day_bounds(d)
    lo_u, hi_u = lo.tz_convert("UTC"), hi.tz_convert("UTC")
    start, end = str(d), str(d + timedelta(days=1))

    px = load_components(store, start, end)
    px = px[px["zone"].isin(zones)]
    prices = {
        key: px.pivot(index="interval_start", columns="zone", values=key).reindex(
            columns=[z for z in ZONE_ORDER if z in zones]
        )
        for key in ("da", "rt", "cong_da", "cong_rt")
    }

    cons_da = binding_summary(store, start, end, "da")
    cons_rt = binding_summary(store, start, end, "rt")

    flows5 = store.query(
        """
        SELECT interface, interval_start, flow_mw,
               CASE WHEN pos_limit_mw < ? THEN pos_limit_mw END AS pos_limit_mw,
               CASE WHEN neg_limit_mw > -? THEN neg_limit_mw END AS neg_limit_mw
        FROM interface_flows_5min
        WHERE interval_start >= ? AND interval_start < ? AND interface IN (?, ?, ?, ?)
        ORDER BY 1, 2
        """,
        [NO_LIMIT, NO_LIMIT, lo_u, hi_u, *KEY_INTERFACES],
    )
    if not flows5.empty:
        flows5["interval_start"] = _local(flows5["interval_start"])
        flows5["label"] = flows5["interface"].map(INTERFACES)
    flows_hourly = interface_hourly(store, start, end, KEY_INTERFACES)

    rt_bind = store.query(
        """
        SELECT interval_start, monitored_facility AS facility, abs(shadow_price) AS abs_sp
        FROM constraints_rt_5min WHERE interval_start >= ? AND interval_start < ?
        """,
        [lo_u, hi_u],
    )
    if not rt_bind.empty:
        rt_bind["interval_start"] = _local(rt_bind["interval_start"])
        rt_bind["group"] = rt_bind["facility"].map(classify_facility)

    close = clock.da_close(d).tz_convert("UTC")
    load = store.query(
        """
        WITH f AS (
            SELECT interval_start, load_mw AS load_fcst FROM load_forecast
            WHERE area = 'NYISO' AND interval_start >= ? AND interval_start < ? AND publish_time <= ?
            QUALIFY row_number() OVER (PARTITION BY interval_start ORDER BY publish_time DESC) = 1
        ), a AS (
            SELECT interval_start,
                   max(CASE WHEN area = 'NYISO' THEN load_mw END) AS load_act,
                   max(CASE WHEN area = 'N.Y.C.' THEN load_mw END) AS load_nyc,
                   max(CASE WHEN area = 'LONGIL' THEN load_mw END) AS load_li
            FROM load_actual_hourly WHERE interval_start >= ? AND interval_start < ? GROUP BY 1
        )
        SELECT a.interval_start, a.load_act, a.load_nyc, a.load_li, f.load_fcst
        FROM a LEFT JOIN f USING (interval_start) ORDER BY 1
        """,
        [lo_u, hi_u, close, lo_u, hi_u],
    )
    if not load.empty:
        load["interval_start"] = _local(load["interval_start"])
        load["miss_mw"] = load["load_fcst"] - load["load_act"]

    fuel = store.query(
        """
        SELECT time_bucket(INTERVAL 1 HOUR, interval_start) AS interval_start, fuel, avg(mw) AS mw
        FROM fuel_mix_5min WHERE interval_start >= ? AND interval_start < ? GROUP BY 1, 2
        """,
        [lo_u, hi_u],
    )
    if not fuel.empty:
        fuel["interval_start"] = _local(fuel["interval_start"])
        fuel = fuel.pivot(index="interval_start", columns="fuel", values="mw").sort_index()

    return {
        "day": d,
        "prices": prices,
        "constraints_da": cons_da,
        "constraints_rt": cons_rt,
        "flows_5min": flows5,
        "flows_hourly": flows_hourly,
        "rt_binding": rt_bind,
        "load": load,
        "fuel": fuel,
    }


def narrative_table(n: dict) -> pd.DataFrame:
    """Hour-by-hour table for a narrated day: prices, spreads, key flows against limits, load."""
    p = n["prices"]
    out = pd.DataFrame(index=p["da"].index)
    for z in ("WEST", "HUD VL", "N.Y.C."):
        if z in p["da"].columns:
            out[f"da_{z}"] = p["da"][z]
            out[f"rt_{z}"] = p["rt"][z]
    if {"HUD VL", "WEST"} <= set(p["rt"].columns):
        out["G-A_da"] = p["da"]["HUD VL"] - p["da"]["WEST"]
        out["G-A_rt"] = p["rt"]["HUD VL"] - p["rt"]["WEST"]
    if {"N.Y.C.", "HUD VL"} <= set(p["rt"].columns):
        out["J-G_da"] = p["da"]["N.Y.C."] - p["da"]["HUD VL"]
        out["J-G_rt"] = p["rt"]["N.Y.C."] - p["rt"]["HUD VL"]
    fh = n["flows_hourly"]
    if not fh.empty:
        for iface, short in (
            ("CENTRAL EAST - VC", "CE"),
            ("SPR/DUN-SOUTH", "DS"),
            ("SCH - HQ_CHPE", "CHPE"),
        ):
            f = fh[fh["interface"] == iface].set_index("interval_start")
            if not f.empty:
                out[f"{short}_flow"] = f["flow_mw"]
                out[f"{short}_limit"] = f["pos_limit_mw"]
    ld = n["load"]
    if not ld.empty:
        ld = ld.set_index("interval_start")
        out["load_act"] = ld["load_act"]
        out["load_fcst"] = ld["load_fcst"]
    out.index = out.index.strftime("%H:%M")
    return out.round(1)


# -- figures --------------------------------------------------------------------------------------
def _style():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update(
        {"figure.dpi": 150, "axes.spines.top": False, "axes.spines.right": False, "font.size": 9}
    )
    return plt


def figure_components(df: pd.DataFrame, pairs: dict[str, pd.DataFrame], out_dir: Path) -> Path:
    plt = _style()
    zy = components_by_zone_year(df)
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    for ax, col, title in (
        (axes[0, 0], "cong_da", "Mean day-ahead congestion component (USD/MWh)"),
        (axes[0, 1], "cong_rt", "Mean real-time congestion component (USD/MWh)"),
    ):
        piv = zy.pivot(index="zone", columns="year", values=col).reindex(ZONE_ORDER)
        piv.plot.barh(ax=ax, width=0.85, colormap="viridis", legend=(ax is axes[0, 0]))
        ax.axvline(0, color="black", lw=0.8)
        ax.set_title(title)
        ax.set_ylabel("")
    axes[0, 0].legend(title="year", fontsize=7, ncol=2)
    for ax, (name, sp) in zip(axes[1], pairs.items()):
        s = spread_summary(sp).set_index("year")
        x = range(len(s))
        w = 0.38
        ax.bar([i - w / 2 for i in x], s["cong_da"], w, color="tab:blue", label="DA congestion")
        ax.bar(
            [i - w / 2 for i in x],
            s["loss_da"],
            w,
            bottom=s["cong_da"],
            color="tab:blue",
            alpha=0.4,
            label="DA loss",
        )
        ax.bar([i + w / 2 for i in x], s["cong_rt"], w, color="tab:red", label="RT congestion")
        ax.bar(
            [i + w / 2 for i in x],
            s["loss_rt"],
            w,
            bottom=s["cong_rt"],
            color="tab:red",
            alpha=0.4,
            label="RT loss",
        )
        ax.set_xticks(list(x))
        ax.set_xticklabels(s.index)
        ax.axhline(0, color="black", lw=0.8)
        ax.set_title(f"Mean spread {name} by year (USD/MWh)")
        ax.legend(fontsize=7)
    fig.suptitle(
        "Zonal spreads are congestion; the upstate-downstate basis dwarfs the city premium", y=1.0
    )
    p = out_dir / "W4-1-congestion-components.png"
    fig.savefig(p, bbox_inches="tight")
    plt.close(fig)
    return p


def figure_binding_by_group(bm: pd.DataFrame, out_dir: Path, market: str = "da") -> Path:
    plt = _style()
    piv = bm.pivot(index="month", columns="group", values="hours").fillna(0)
    piv = piv.reindex(columns=[g for g in GROUP_ORDER if g in piv.columns])
    fig, ax = plt.subplots(figsize=(12, 4.5))
    piv.plot.area(ax=ax, lw=0, colormap="tab10", alpha=0.9)
    ax.set_ylabel(f"facility-hours binding per month ({market.upper()})")
    ax.set_xlabel("")
    ax.legend(fontsize=7, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.08))
    ax.set_title(
        "Which constraints bind, by month: Central East faded in 2024, local constraints did not"
    )
    p = out_dir / f"W4-2-binding-by-group-{market}.png"
    fig.savefig(p, bbox_inches="tight")
    plt.close(fig)
    return p


def figure_central_east(
    ce_month: pd.DataFrame, im: pd.DataFrame, ga: pd.DataFrame, out_dir: Path
) -> Path:
    """Monthly: DA hours Central East bound, hours flow >= 95% of limit, limit, and the G-A spread."""
    plt = _style()
    fig, axes = plt.subplots(2, 1, figsize=(12, 7), sharex=True)
    ax = axes[0]
    cem = ce_month.groupby("month")["hours"].sum() if not ce_month.empty else pd.Series(dtype=float)
    ax.bar(cem.index, cem.values, width=20, color="tab:blue", alpha=0.8, label="DA hours binding")
    ce_i = (
        im[im["interface"] == "CENTRAL EAST - VC"].set_index("month")
        if not im.empty
        else pd.DataFrame()
    )
    if not ce_i.empty:
        ax.plot(
            ce_i.index,
            ce_i["hours_ge95"],
            color="tab:red",
            lw=1.3,
            marker=".",
            ms=3,
            label="RT hours flow >= 95% of limit",
        )
        ax2 = ax.twinx()
        ax2.plot(
            ce_i.index,
            ce_i["pos_limit_mw"],
            color="black",
            lw=1.0,
            ls="--",
            label="mean limit (MW)",
        )
        ax2.plot(ce_i.index, ce_i["flow_mw"], color="grey", lw=1.0, label="mean flow (MW)")
        ax2.set_ylabel("MW")
        ax2.spines["right"].set_visible(True)
        ax2.legend(fontsize=7, loc="upper right")
    ax.set_ylabel("hours per month")
    ax.legend(fontsize=7, loc="upper left")
    ax.set_title("Central East: binding hours, hours near the limit, and the limit itself")
    ax = axes[1]
    g = ga.copy()
    g["month"] = g["interval_start"].dt.tz_localize(None).dt.to_period("M").dt.to_timestamp()
    gm = g.groupby("month")[["spread_da", "spread_rt"]].mean()
    ax.plot(gm.index, gm["spread_da"], color="tab:blue", label="DA")
    ax.plot(gm.index, gm["spread_rt"], color="tab:red", label="RT")
    ax.axhline(0, color="black", lw=0.8)
    ax.set_ylabel("HUD VL - WEST, USD/MWh")
    ax.set_title("The upstate-downstate basis (Zone G minus Zone A), monthly mean")
    ax.legend(fontsize=7)
    p = out_dir / "W4-3-central-east.png"
    fig.savefig(p, bbox_inches="tight")
    plt.close(fig)
    return p


def figure_day(n: dict, out_dir: Path, title: str | None = None) -> Path:
    plt = _style()
    day = n["day"]
    p = n["prices"]
    fig, axes = plt.subplots(2, 2, figsize=(13, 8))
    colors = {
        "WEST": "tab:blue",
        "CENTRL": "tab:cyan",
        "CAPITL": "tab:olive",
        "HUD VL": "tab:green",
        "N.Y.C.": "tab:red",
        "LONGIL": "tab:purple",
    }
    hours = p["da"].index
    ax = axes[0, 0]
    for z in p["da"].columns:
        ax.plot(hours, p["rt"][z], color=colors.get(z), lw=1.4, label=f"{z} RT")
        ax.plot(hours, p["da"][z], color=colors.get(z), lw=1.0, ls="--", alpha=0.8)
    ax.set_title("Zonal LBMP: real time (solid) and day-ahead (dashed), USD/MWh")
    ax.legend(fontsize=7, ncol=2)
    ax = axes[0, 1]
    for z in p["cong_rt"].columns:
        ax.plot(hours, p["cong_rt"][z], color=colors.get(z), lw=1.4, label=z)
    ax.axhline(0, color="black", lw=0.8)
    ax.set_title("Real-time congestion component by zone, USD/MWh")
    ax.legend(fontsize=7, ncol=2)
    f5 = n["flows_5min"]
    rb = n["rt_binding"]
    for ax, iface, group in (
        (axes[1, 0], "CENTRAL EAST - VC", "Central East"),
        (axes[1, 1], "SPR/DUN-SOUTH", "Dunwoodie-Sprain Brook 345 kV"),
    ):
        f = f5[f5["interface"] == iface] if not f5.empty else pd.DataFrame()
        if f.empty:
            ax.text(
                0.5,
                0.5,
                "no 5-minute flow data for this day",
                ha="center",
                va="center",
                transform=ax.transAxes,
            )
        else:
            ax.plot(f["interval_start"], f["flow_mw"], color="tab:blue", lw=1.2, label="flow (MW)")
            ax.plot(
                f["interval_start"],
                f["pos_limit_mw"],
                color="black",
                lw=1.0,
                ls="--",
                label="limit (MW)",
            )
            if iface == "SCH - HQ_CHPE":
                ax.plot(f["interval_start"], f["neg_limit_mw"], color="black", lw=0.8, ls=":")
            ax.legend(fontsize=7, loc="lower left")
        if not rb.empty:
            b = rb[rb["group"] == group]
            for ts in b["interval_start"].unique():
                ax.axvspan(ts, ts + pd.Timedelta(minutes=5), color="tab:red", alpha=0.15, lw=0)
        short = group.replace(" 345 kV", "")
        ax.set_title(
            f"{INTERFACES[iface]}: 5-min flow vs limit (red = {short} facility binding in RT)",
            fontsize=8,
        )
    for ax in axes.flat:
        ax.set_xlim(hours[0], hours[-1] + pd.Timedelta(hours=1))
        ax.tick_params(axis="x", labelrotation=0, labelsize=7)
    import matplotlib.dates as mdates

    for ax in axes.flat:
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%H", tz=TZ))
    fig.suptitle(title or f"{day}: one operating day", y=1.0)
    out = out_dir / f"W4-day-{day}.png"
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    return out
