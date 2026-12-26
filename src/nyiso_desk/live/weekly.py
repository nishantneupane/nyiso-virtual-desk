"""Weekly desk notes, written from the live files.

`desk live weekly` writes `notes/weekly/YYYY-MM-DD.md`, one per operating week (Monday to
Sunday, named by the Sunday), from `bids/`, `live/results`, `live/settled`, `live/forecasts` and
`live/runs.csv`. Nothing is recomputed from market data and nothing is typed by hand: the note is
a deterministic function of those files, so rerunning it after a late settlement updates the week
and rerunning it on unchanged files changes nothing. The results workflow runs it after every
settlement; the Monday run is the one that completes a week.

The numbers are the dashboard's (`live.dashboard.track_record`), cut to the week, and the week's
P&L is read against the Week 8 held-out reference for the same ladder.
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from nyiso_desk.live import dashboard as DB
from nyiso_desk.live.desk import LiveConfig, Paths, load_live_config

WEEKLY_DIR = "notes/weekly"
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


# -- weeks ----------------------------------------------------------------------------------------
def week_ending(day: date) -> date:
    """The Sunday on or after `day`."""
    return day + timedelta(days=(6 - day.weekday()) % 7)


def week_days(sunday: date) -> list[date]:
    monday = sunday - timedelta(days=6)
    return [monday + timedelta(days=i) for i in range(7)]


def complete_weeks(paths: Paths, today: date) -> list[date]:
    """Sundays of every week that has started since the first sheet and ended before `today`."""
    days = paths.sheet_days()
    if not days:
        return []
    out = []
    sunday = week_ending(days[0])
    while sunday < today:
        out.append(sunday)
        sunday += timedelta(days=7)
    return out


# -- the week's tables ------------------------------------------------------------------------
def _in_week(df: pd.DataFrame, sunday: date, col: str = "day") -> pd.DataFrame:
    if df.empty or col not in df.columns:
        return df.iloc[0:0]
    d = pd.to_datetime(df[col]).dt.normalize()
    lo = pd.Timestamp(sunday - timedelta(days=6))
    return df[(d >= lo) & (d <= pd.Timestamp(sunday))].copy()


def week_tables(paths: Paths, sunday: date) -> dict:
    track = DB.track_record(paths)
    runs = DB.load_runs(paths)
    settled_all = DB.load_settled(paths)
    return {
        "track_all": track,
        "track": _in_week(track, sunday),
        "settled_all": settled_all,
        "settled": _in_week(settled_all, sunday),
        "results": _in_week(DB.load_results(paths), sunday),
        "forecasts": _in_week(DB.load_forecasts(paths), sunday),
        "runs": _in_week(runs, sunday, "operating_day"),
    }


def _cleared(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty or "cleared" not in df.columns:
        return df.iloc[0:0]
    return df[df["cleared"].astype(str).eq("True")]


def record_stats(track: pd.DataFrame) -> dict:
    """Totals over the settled days of a track table: the dashboard's arithmetic, in one place."""
    s = track[track["settled"].eq(True)] if not track.empty else track
    out: dict[str, Any] = {"days_settled": len(s)}
    if s.empty:
        return out
    pnl = s["pnl"].astype(float)
    mwh = float(s["mwh"].sum())
    cum = pnl.cumsum()
    out.update(
        {
            "mwh": mwh,
            "pnl_gross": float(s["pnl_gross"].sum()),
            "charges": float(s["charges"].sum()),
            "pnl": float(pnl.sum()),
            "pnl_ladder": float(s["pnl_ladder"].sum()),
            "pnl_per_mwh": float(pnl.sum() / mwh) if mwh else np.nan,
            "hit_rate_days": float((pnl > 0).mean()),
            "mean_daily": float(pnl.mean()),
            "sd_daily": float(pnl.std(ddof=1)) if len(pnl) > 1 else np.nan,
            "max_drawdown": float((cum.cummax() - cum).max()),
            "best_day": s.loc[pnl.idxmax(), "day"],
            "best_pnl": float(pnl.max()),
            "worst_day": s.loc[pnl.idxmin(), "day"],
            "worst_pnl": float(pnl.min()),
        }
    )
    if len(pnl) > 1 and out["sd_daily"]:
        out["sharpe"] = float(out["mean_daily"] / out["sd_daily"] * np.sqrt(365))
    return out


def week_stats(t: dict, sunday: date) -> dict:
    """Everything the note says about one week, as numbers."""
    track = t["track"]
    days = week_days(sunday)
    st: dict[str, Any] = {"sunday": sunday, "monday": days[0], "n_days": 7}
    st["track"] = track
    st["days_with_sheet"] = len(track)
    st["days_before_start"] = (
        sum(d < t["track_all"]["day"].min().date() for d in days) if not t["track_all"].empty else 7
    )
    st["days_missing"] = 7 - st["days_with_sheet"] - st["days_before_start"]
    if not track.empty:
        clean = (
            track["status"].eq("ok") & track["before_close"] & track["trigger"].isin(DB.UNATTENDED)
        )
        st["days_clean"] = int(clean.sum())
        st["days_late"] = int(track["status"].eq("late").sum())
        st["days_stand_down"] = int(track["status"].eq("stand_down").sum())
        st["steps_per_day"] = float(track["n_bids"].mean())
        st["mw_offered_per_day"] = float(track["mw_offered"].mean())
        st["streak"] = DB.clean_streak(t["track_all"])
    st.update(record_stats(track))
    settled = _cleared(t["settled"])
    if not settled.empty:
        g = (
            settled.groupby(["zone", "side"])
            .agg(steps=("mwh", "size"), mwh=("mwh", "sum"), pnl=("pnl", "sum"))
            .reset_index()
        )
        g["pnl_per_mwh"] = g["pnl"] / g["mwh"]
        st["by_zone_side"] = g
        side = settled.groupby("side").agg(mwh=("mwh", "sum"), pnl=("pnl", "sum"))
        st["by_side"] = side
        zd = settled.groupby(["day", "zone"])["pnl"].sum().sort_values()
        st["worst_zone_days"] = zd.head(3)
        st["best_zone_days"] = zd.tail(3).iloc[::-1]
        st["tail_hours"] = int(settled["tail"].astype(str).eq("True").sum())
    results = t["results"]
    if not results.empty:
        st["steps_offered"] = len(results)
        c = _cleared(results)
        st["steps_cleared"] = len(c)
        st["clear_rate"] = float(len(c) / len(results)) if len(results) else np.nan
        if not c.empty:
            st["clear_rate_vs"] = float(
                len(c[c["side"] == "VS"]) / max(len(results[results["side"] == "VS"]), 1)
            )
            st["clear_rate_vl"] = float(
                len(c[c["side"] == "VL"]) / max(len(results[results["side"] == "VL"]), 1)
            )
            itm = c["in_the_money"].dropna()
            if not itm.empty:
                st["in_the_money_median"] = float(itm.median())
            share = c["share_of_market"].dropna()
            if not share.empty:
                st["share_of_market_median"] = float(share.median())
    f = t["forecasts"]
    if not f.empty and "rt" in f.columns:
        f = f.dropna(subset=["rt"])
        if not f.empty:
            st["coverage90"] = float(((f["rt"] >= f["q05"]) & (f["rt"] <= f["q95"])).mean())
            st["mae50"] = float((f["rt"] - f["q50"]).abs().median())
            st["zone_hours_scored"] = len(f)
    runs = t["runs"]
    if not runs.empty:
        st["runs"] = runs
        st["runs_not_ok"] = runs[~runs["status"].isin(["ok", "skip", "waiting"])]
    st["record"] = record_stats(t["track_all"])
    return st


# -- the note ------------------------------------------------------------------------------------
def _d(day) -> str:
    d = pd.Timestamp(day)
    return f"{DAYS[d.weekday()]} {d.day} {d:%B}"


def _n(n, singular: str, plural: str | None = None) -> str:
    n = int(n)
    word = singular if n == 1 else (plural or singular + "s")
    return f"{n:,} {word}"


def _pm(v, fmt="{:,.0f}") -> str:
    """Signed money: -$1,234 or $1,234. The sign follows the rounded figure, so -0.4 in whole dollars is $0."""
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return ""
    s = fmt.format(abs(v))
    negative = v < 0 and any(ch in "123456789" for ch in s)
    return f"-${s}" if negative else f"${s}"


def render_weekly(st: dict, cfg: LiveConfig, ref: dict | None) -> str:
    sunday, monday = st["sunday"], st["monday"]
    L: list[str] = []
    L.append(f"# Desk note, week ending Sunday {sunday.day} {sunday:%B %Y}")
    L.append("")
    L.append(
        f"_Operating days {_d(monday)} to {_d(sunday)} {sunday.year}. Written by "
        "`desk live weekly` from `bids/`, `live/results`, `live/settled`, `live/forecasts` and "
        "`live/runs.csv`; it is regenerated whenever those files change and nothing in it is "
        "typed by hand. Day-ahead bids are placed by the frozen ladder in `desk.yaml` before "
        "05:00 ET; P&L is settled on NYISO's hourly real-time price net of the "
        f"${cfg.settlement_charge:.4f}/MWh Schedule 1 charge._"
    )
    L.append("")
    # -- one paragraph
    L.append("## The week")
    L.append("")
    n_sheet = st["days_with_sheet"]
    if n_sheet == 0:
        if st["days_before_start"] == 7:
            L.append("The desk had not started: no operating day of this week has a sheet.")
        else:
            L.append(
                f"No sheet was placed on any of the {7 - st['days_before_start']} operating days "
                "after the desk started. That is a failure of the bids job, not a market view."
            )
        L.append("")
        _runs_and_record(L, st, ref)
        return "\n".join(L) + "\n"
    parts = [f"The desk placed a sheet on {n_sheet} of 7 operating days"]
    if st["days_before_start"]:
        parts.append(f"({st['days_before_start']} fell before the desk's first day)")
    detail = []
    detail.append(f"{st.get('days_clean', 0)} from scheduled runs that finished before the close")
    if st.get("days_late"):
        detail.append(f"{st['days_late']} late")
    if st.get("days_stand_down"):
        detail.append(f"{st['days_stand_down']} stood down with an empty sheet")
    if st.get("days_missing", 0) > 0:
        detail.append(f"{st['days_missing']} with no sheet at all")
    sentence = " ".join(parts) + ": " + ", ".join(detail) + "."
    L.append(sentence)
    L.append(
        f"It offered {st.get('steps_per_day', 0):,.0f} steps and {st.get('mw_offered_per_day', 0):,.0f} MW "
        "a day on average."
    )
    if st.get("days_settled", 0) > 0:
        s = st
        charge_line = (
            f"{_pm(s['pnl'])} net of charges on {s['mwh']:,.0f} MWh over "
            f"{_n(s['days_settled'], 'settled day')}, {_pm(s['pnl_per_mwh'], '{:,.2f}')} per MWh"
        )
        if ref:
            charge_line += (
                f" against the Week 8 reference of ${ref['pnl_per_mwh']:.2f} per MWh "
                f"({ref['window']})"
            )
        charge_line += (
            f". At the ladder's own ${0.50:.2f} charge assumption the week is "
            f"{_pm(s['pnl_ladder'])}."
        )
        L.append(charge_line)
        if s["days_settled"] == 1:
            L.append(f"The only settled day is {_d(s['best_day'])} ({_pm(s['best_pnl'])}).")
        else:
            L.append(
                f"The best day was {_d(s['best_day'])} ({_pm(s['best_pnl'])}) and the worst "
                f"{_d(s['worst_day'])} ({_pm(s['worst_pnl'])}); "
                f"{s['hit_rate_days']:.0%} of settled days were positive."
            )
        if "by_side" in st:
            side = st["by_side"]
            bits = []
            for k, name in (("VS", "virtual supply"), ("VL", "virtual load")):
                if k in side.index:
                    r = side.loc[k]
                    per = r["pnl"] / r["mwh"] if r["mwh"] else np.nan
                    bits.append(
                        f"{name} {_pm(r['pnl'])} on {r['mwh']:,.0f} MWh ({_pm(per, '{:,.2f}')}/MWh)"
                    )
            L.append("By side: " + "; ".join(bits) + ".")
        if st.get("tail_hours"):
            L.append(
                f"{_n(st['tail_hours'], 'cleared step')} settled outside the forecast's 90% "
                "band (the tail the CVaR budget sizes against)."
            )
    else:
        L.append("No day of the week is settled yet.")
    if "coverage90" in st:
        L.append(
            f"The forecast's 90% band held real time in {st['coverage90']:.0%} of "
            f"{st['zone_hours_scored']:,} zone-hours (the backtest's figure was 82%), with a "
            f"median absolute error of ${st['mae50']:.2f} at the median."
        )
    if "clear_rate" in st:
        line = (
            f"{st['steps_cleared']:,} of {st['steps_offered']:,} steps cleared "
            f"({st.get('clear_rate_vs', np.nan):.0%} of supply steps, "
            f"{st.get('clear_rate_vl', np.nan):.0%} of load steps)"
        )
        if "in_the_money_median" in st:
            line += (
                f"; the median cleared step was ${st['in_the_money_median']:.2f} inside the "
                "day-ahead price"
            )
        if "share_of_market_median" in st:
            line += (
                f" and was {st['share_of_market_median']:.0%} of the virtual MW NYISO "
                "scheduled on that side of that zone-hour"
            )
        L.append(line + ".")
    L.append("")
    # -- day by day
    track = st.get("track")
    L.append("## Day by day")
    L.append("")
    cols = [
        "day",
        "run",
        "steps",
        "cleared",
        "MWh",
        "gross",
        "charges",
        "net",
        "net/MWh",
        "steps positive",
        "90% coverage",
    ]
    rows = []
    for d in week_days(sunday):
        row = dict.fromkeys(cols, "")
        row["day"] = f"{DAYS[d.weekday()][:3]} {d:%Y-%m-%d}"
        r = None
        if track is not None and not track.empty:
            m = track[track["day"].dt.date == d]
            r = m.iloc[0] if not m.empty else None
        if r is None:
            row["run"] = "before start" if d < st.get("first_day", d) else "no sheet"
            rows.append(row)
            continue
        run = r["status"] + ("" if r["before_close"] else ", after close")
        if r["trigger"] and r["trigger"] not in DB.UNATTENDED:
            run += f", {r['trigger']}"
        row.update(
            {
                "run": run,
                "steps": str(int(r["n_bids"])),
                "cleared": "" if pd.isna(r["n_cleared"]) else str(int(r["n_cleared"])),
                "MWh": DB._num(r["mwh"], "{:,.0f}"),
                "gross": DB._money(r["pnl_gross"]),
                "charges": DB._money(r["charges"]),
                "net": DB._money(r["pnl"]),
                "net/MWh": DB._num(r["pnl"] / r["mwh"] if r["mwh"] else np.nan),
                "steps positive": DB._num(r["hit_rate_steps"], "{:.0%}"),
                "90% coverage": DB._num(r["coverage90"], "{:.0%}"),
            }
        )
        rows.append(row)
    L.append(DB._table(pd.DataFrame(rows, columns=cols)))
    L.append("")
    # -- by zone and side
    if "by_zone_side" in st:
        L.append("## By zone and side")
        L.append("")
        g = st["by_zone_side"].copy()
        g["mwh"] = g["mwh"].map("{:,.0f}".format)
        g["pnl"] = g["pnl"].map(_pm)
        g["pnl_per_mwh"] = g["pnl_per_mwh"].map(lambda v: _pm(v, "{:,.2f}"))
        g.columns = ["zone", "side", "steps cleared", "MWh", "net", "net/MWh"]
        L.append(DB._table(g))
        L.append("")
        L.append("Largest zone-days:")
        L.append("")
        for name, ser in (("best", st["best_zone_days"]), ("worst", st["worst_zone_days"])):
            items = [f"{z} on {_d(d)} {_pm(v)}" for (d, z), v in ser.items()]
            L.append(f"- {name}: " + "; ".join(items))
        L.append("")
    _runs_and_record(L, st, ref)
    return "\n".join(L) + "\n"


def _runs_and_record(L: list[str], st: dict, ref: dict | None) -> None:
    L.append("## Runs")
    L.append("")
    runs = st.get("runs")
    if runs is None or runs.empty:
        L.append("No runs are recorded for the week's operating days.")
    else:
        bad = st.get("runs_not_ok")
        n_bids = int((runs["job"] == "bids").sum())
        n_res = int((runs["job"] == "results").sum())
        L.append(
            f"{_n(n_bids, 'bids run')} and {_n(n_res, 'results run')} touched the week's "
            f"operating days; {0 if bad is None else len(bad)} ended in a status other than ok, skip or waiting."
        )
        if bad is not None and not bad.empty:
            L.append("")
            b = bad[["job", "operating_day", "started_et", "status", "detail"]].copy()
            b["detail"] = b["detail"].str.slice(0, 120)
            L.append(DB._table(b))
        if "streak" in st:
            L.append("")
            L.append(
                f"Consecutive clean days at the end of the week: {st['streak']} "
                "(scheduled run, sheet finished before the 05:00 ET close)."
            )
    L.append("")
    # -- the record so far
    rec = st.get("record", {})
    L.append("## The record so far")
    L.append("")
    if rec.get("days_settled", 0) > 0:
        line = (
            f"{_n(rec['days_settled'], 'settled day')} since the desk started: "
            f"{_pm(rec['pnl'])} net on "
            f"{rec['mwh']:,.0f} MWh, {_pm(rec['pnl_per_mwh'], '{:,.2f}')} per MWh, "
            f"{rec['hit_rate_days']:.0%} of days positive, worst day {_pm(rec['worst_pnl'])}, "
            f"largest drawdown {_pm(-rec['max_drawdown'])}"
        )
        if "sharpe" in rec and rec["days_settled"] >= DB.SHARPE_FROM_DAY:
            line += f", annualised Sharpe {rec['sharpe']:.1f}"
        line += "."
        if ref:
            line += (
                f" The ladder's held-out backtest did ${ref['pnl_per_mwh']:.2f} per MWh at a "
                f"Sharpe of {ref['sharpe']:.1f} with {ref['hit_rate_days']:.0%} of days positive."
            )
        L.append(line)
    else:
        L.append("Nothing is settled yet.")
    L.append("")
    L.append("Dashboard: `live/README.md`. Method: `notes/W9-live-desk.md`.")


def write_weekly(
    paths: Paths, sunday: date, cfg: LiveConfig | None = None, out_dir: Path | None = None
) -> Path:
    cfg = cfg or load_live_config()
    t = week_tables(paths, sunday)
    st = week_stats(t, sunday)
    if not t["track_all"].empty:
        st["first_day"] = t["track_all"]["day"].min().date()
    text = render_weekly(st, cfg, DB.reference(paths.root))
    out_dir = out_dir or (paths.root / WEEKLY_DIR)
    out_dir.mkdir(parents=True, exist_ok=True)
    p = out_dir / f"{sunday:%Y-%m-%d}.md"
    if not p.exists() or p.read_text() != text:
        p.write_text(text)
    return p


def write_all(
    paths: Paths, today: date | None = None, cfg: LiveConfig | None = None, out_dir=None
) -> list[Path]:
    """Write (or refresh) the note of every complete week since the first sheet."""
    today = today or date.today()
    cfg = cfg or load_live_config()
    return [write_weekly(paths, s, cfg, out_dir) for s in complete_weeks(paths, today)]
