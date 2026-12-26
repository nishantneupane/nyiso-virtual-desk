"""The live dashboard: the track record from the committed files, as a README and figures.

Nothing here reads the store or the model. Sheets, forecasts, results, settlements and the run
log are the inputs, so the page can be rebuilt by anyone from the repository with
`desk live dashboard`. The backtest reference is the held-out row of the Week 8 grid.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from nyiso_desk.live.desk import RUN_COLUMNS, LiveConfig, Paths, now_et
from nyiso_desk.research.dart import ZONE_ORDER

GRID_CSV = "notes/figures/W8-grid.csv"
TRACK_COLUMNS = [
    "day",
    "status",
    "before_close",
    "trigger",
    "model_month",
    "n_bids",
    "mw_offered",
    "n_cleared",
    "mwh",
    "pnl_gross",
    "charges",
    "pnl",
    "pnl_ladder",
    "hit_rate_steps",
    "coverage90",
    "mae50",
    "in_the_money_median",
    "share_of_market_median",
    "settled",
]


# -- inputs ------------------------------------------------------------------------------------
def load_runs(paths: Paths) -> pd.DataFrame:
    if not paths.runs.exists():
        return pd.DataFrame(columns=RUN_COLUMNS)
    return pd.read_csv(paths.runs, dtype=str).fillna("")


def _stack(folder: Path) -> pd.DataFrame:
    frames = []
    for p in sorted(folder.glob("????-??-??.csv")):
        df = pd.read_csv(p)
        if df.empty:
            continue
        df.insert(0, "day", pd.Timestamp(p.stem))
        frames.append(df)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def load_sheets(paths: Paths) -> pd.DataFrame:
    return _stack(paths.bids_dir)


def load_forecasts(paths: Paths) -> pd.DataFrame:
    return _stack(paths.live / "forecasts")


def load_results(paths: Paths) -> pd.DataFrame:
    return _stack(paths.live / "results")


def load_settled(paths: Paths) -> pd.DataFrame:
    return _stack(paths.live / "settled")


# -- the track record --------------------------------------------------------------------------
def track_record(paths: Paths) -> pd.DataFrame:
    """One row per operating day with a sheet: what was bid, what cleared, what it earned."""
    days = paths.sheet_days()
    if not days:
        return pd.DataFrame(columns=TRACK_COLUMNS)
    t = pd.DataFrame({"day": pd.to_datetime([str(d) for d in days])})
    runs = load_runs(paths)
    bids_runs = runs[runs["job"] == "bids"].copy()
    if not bids_runs.empty:
        bids_runs["day"] = pd.to_datetime(bids_runs["operating_day"])
        last = bids_runs.groupby("day").tail(1)
        t = t.merge(
            last[["day", "status", "before_close", "trigger", "model_month"]], on="day", how="left"
        )
    for c in ("status", "before_close", "trigger", "model_month"):
        if c not in t.columns:
            t[c] = ""
    t["before_close"] = t["before_close"].astype(str).eq("True")
    sheets = load_sheets(paths)
    if not sheets.empty:
        g = sheets.groupby("day").agg(n_bids=("mw", "size"), mw_offered=("mw", "sum"))
        t = t.merge(g, on="day", how="left")
    t["n_bids"] = t.get("n_bids", pd.Series(dtype=float)).fillna(0).astype(int)
    t["mw_offered"] = t.get("mw_offered", pd.Series(dtype=float)).fillna(0.0)
    results = load_results(paths)
    if not results.empty:
        cleared = results[results["cleared"].astype(str).eq("True")]
        g = results.groupby("day").agg(
            n_cleared=("cleared", lambda s: int(s.astype(str).eq("True").sum()))
        )
        gc = cleared.groupby("day").agg(
            in_the_money_median=("in_the_money", "median"),
            share_of_market_median=("share_of_market", "median"),
        )
        t = t.merge(g, on="day", how="left").merge(gc, on="day", how="left")
    settled = load_settled(paths)
    if not settled.empty:
        trades = settled[settled["cleared"].astype(str).eq("True")]
        g = settled.groupby("day").agg(
            mwh=("mwh", "sum"),
            pnl_gross=("pnl_gross", "sum"),
            charges=("charges", "sum"),
            pnl=("pnl", "sum"),
            pnl_ladder=("pnl_ladder", "sum"),
        )
        g["settled"] = True
        hit = trades.groupby("day")["pnl"].apply(
            lambda s: float((s > 0).mean()) if len(s) else np.nan
        )
        g["hit_rate_steps"] = hit
        t = t.merge(g, on="day", how="left")
    forecasts = load_forecasts(paths)
    if not forecasts.empty and "rt" in forecasts.columns:
        f = forecasts.dropna(subset=["rt"])
        if not f.empty:
            f = f.assign(
                in90=(f["rt"] >= f["q05"]) & (f["rt"] <= f["q95"]), ae50=(f["rt"] - f["q50"]).abs()
            )
            g = f.groupby("day").agg(coverage90=("in90", "mean"), mae50=("ae50", "median"))
            t = t.merge(g, on="day", how="left")
    for c in TRACK_COLUMNS:
        if c not in t.columns:
            t[c] = np.nan
    t["settled"] = t["settled"].eq(True)
    return t[TRACK_COLUMNS].sort_values("day", ignore_index=True)


# Runs no hand started: GitHub's own cron, or an outside scheduler dispatching the workflow.
UNATTENDED = ("schedule", "outside-cron")
SHARPE_FROM_DAY = 10  # the dashboard and the weekly note print an annualised Sharpe from here


def clean_streak(track: pd.DataFrame) -> int:
    """Consecutive latest days whose sheet came from an unattended run (UNATTENDED) before the close."""
    n = 0
    for _, r in track.sort_values("day", ascending=False).iterrows():
        if r["status"] == "ok" and bool(r["before_close"]) and r["trigger"] in UNATTENDED:
            n += 1
        else:
            break
    return n


def summary(settled: pd.DataFrame) -> dict:
    """Headline numbers over the settled days, with the Week 7 scoring code."""
    from nyiso_desk.sim import backtest as B

    if settled.empty:
        return {}
    daily = B.daily_pnl(settled)
    m = B.metrics(daily, settled)
    m["pnl_ladder"] = float(settled["pnl_ladder"].sum())
    return m


def reference(root: Path) -> dict | None:
    """The selected ladder's held-out numbers from the Week 8 grid, if the CSV is in the repo."""
    p = root / GRID_CSV
    if not p.exists():
        return None
    grid = pd.read_csv(p)
    sel = grid[grid["selected"].astype(str).eq("True")]
    if sel.empty:
        return None
    r = sel.iloc[0]
    return {
        "pnl_per_mwh": float(r["hold_pnl_per_mwh"]),
        "sharpe": float(r["hold_sharpe"]),
        "hit_rate_days": float(r["hold_hit_rate_days"]),
        "mwh_per_day": float(r["hold_mwh_per_day"]),
        "max_drawdown": float(r["hold_max_drawdown"]),
        "window": "held-out 2024 to November 2026",
    }


# -- figures -----------------------------------------------------------------------------------
def make_figures(
    track: pd.DataFrame, settled: pd.DataFrame, forecasts: pd.DataFrame, out_dir: Path
) -> list[Path]:
    from nyiso_desk.sim.backtest import _style

    plt = _style()
    out_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    done = track[track["settled"]]
    if done.empty:
        return paths

    fig, ax = plt.subplots(figsize=(8, 3.6))
    ax.step(done["day"], done["pnl"].cumsum(), where="post", lw=1.8, label="net, Schedule 1 charge")
    ax.step(
        done["day"],
        done["pnl_ladder"].cumsum(),
        where="post",
        lw=1.0,
        ls="--",
        label="net at the ladder's $0.50 assumption",
    )
    ax.axhline(0, color="black", lw=0.6)
    ax.set_title("Live desk: cumulative net P&L by settled operating day")
    ax.set_ylabel("$")
    ax.legend(fontsize=8, frameon=False)
    fig.autofmt_xdate()
    p = out_dir / "L1-cumulative-pnl.png"
    fig.savefig(p, bbox_inches="tight")
    plt.close(fig)
    paths.append(p)

    fig, ax = plt.subplots(figsize=(8, 3.2))
    colors = np.where(done["pnl"] >= 0, "#2a7f62", "#b5443c")
    ax.bar(done["day"], done["pnl"], color=colors, width=0.8)
    ax.axhline(0, color="black", lw=0.6)
    ax.set_title("Daily net P&L")
    ax.set_ylabel("$")
    fig.autofmt_xdate()
    p = out_dir / "L2-daily-pnl.png"
    fig.savefig(p, bbox_inches="tight")
    plt.close(fig)
    paths.append(p)

    if not settled.empty:
        trades = settled[settled["cleared"].astype(str).eq("True")]
        if not trades.empty:
            piv = (
                trades.pivot_table(index="zone", columns="side", values="pnl", aggfunc="sum")
                .reindex(ZONE_ORDER)
                .fillna(0.0)
            )
            fig, ax = plt.subplots(figsize=(8, 3.4))
            piv.plot.bar(ax=ax, width=0.8, color={"VS": "#1f5f8b", "VL": "#c98a1a"})
            ax.axhline(0, color="black", lw=0.6)
            ax.set_title("Net P&L by zone and side, all settled days")
            ax.set_xlabel("")
            ax.set_ylabel("$")
            ax.legend(title="", frameon=False)
            p = out_dir / "L3-by-zone-side.png"
            fig.savefig(p, bbox_inches="tight")
            plt.close(fig)
            paths.append(p)

    if not forecasts.empty and "rt" in forecasts.columns:
        f = forecasts.dropna(subset=["rt"])
        if not f.empty:
            last = f["day"].max()
            zone = "N.Y.C." if "N.Y.C." in set(f["zone"]) else min(f["zone"].unique())
            z = f[(f["day"] == last) & (f["zone"] == zone)].sort_values("hour")
            fig, ax = plt.subplots(figsize=(8, 3.6))
            ax.fill_between(
                z["hour"], z["q05"], z["q95"], color="#9ecae1", alpha=0.5, label="forecast 90% band"
            )
            if {"q25", "q75"} <= set(z.columns):
                ax.fill_between(
                    z["hour"], z["q25"], z["q75"], color="#4292c6", alpha=0.4, label="50% band"
                )
            ax.plot(z["hour"], z["q50"], color="#08306b", lw=1.2, label="median")
            if "da" in z.columns:
                ax.plot(z["hour"], z["da"], "o", color="#c98a1a", ms=4, label="DA")
            ax.plot(z["hour"], z["rt"], color="#b5443c", lw=1.6, label="RT (settlement)")
            if not settled.empty:
                s = settled[(settled["day"] == last) & (settled["zone"] == zone)]
                s = s[s["cleared"].astype(str).eq("True")]
                vs, vl = s[s["side"] == "VS"], s[s["side"] == "VL"]
                ax.plot(
                    vs["hour"],
                    vs["price"],
                    "^",
                    color="#1f5f8b",
                    ms=6,
                    label="cleared supply steps",
                )
                ax.plot(
                    vl["hour"], vl["price"], "v", color="#6a3d9a", ms=6, label="cleared load steps"
                )
            ax.set_title(
                f"{zone}, {last:%Y-%m-%d}: the forecast, the DA, the RT, the steps that cleared"
            )
            ax.set_xlabel("hour (ET)")
            ax.set_ylabel("$/MWh")
            ax.legend(fontsize=7, ncol=3, frameon=False)
            p = out_dir / "L4-latest-day.png"
            fig.savefig(p, bbox_inches="tight")
            plt.close(fig)
            paths.append(p)
    return paths


# -- the page ----------------------------------------------------------------------------------
def _money(v) -> str:
    """Whole dollars. round() gives an int, so -0.0 and -0.4 print as $0, never $-0."""
    return "" if v is None or (isinstance(v, float) and np.isnan(v)) else f"${round(float(v)):,}"


def _num(v, fmt="{:.2f}") -> str:
    return "" if v is None or (isinstance(v, float) and np.isnan(v)) else fmt.format(v)


def _table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join("" if pd.isna(v) else str(v) for v in r.tolist()) + " |")
    return "\n".join(lines)


def render(
    paths: Paths,
    cfg: LiveConfig,
    track: pd.DataFrame,
    stats: dict,
    ref: dict | None,
    runs: pd.DataFrame,
    settled: pd.DataFrame,
    results: pd.DataFrame,
    figures: list[Path],
) -> str:
    now = now_et()
    L: list[str] = []
    L.append("# Live desk")
    L.append("")
    L.append(
        f"_Rebuilt {now:%Y-%m-%d %H:%M} ET from the files in this folder by `desk live dashboard`. "
        "Bids come from the frozen ladder in `desk.yaml` on the month's committed model; the jobs "
        "are GitHub Actions workflows and nothing here is edited by hand._"
    )
    L.append("")
    days = track["day"].tolist()
    settled_days = track[track["settled"]]
    streak = clean_streak(track)
    model_month = next((m for m in reversed(track["model_month"].tolist()) if m), "")
    last_run = runs.tail(1)
    L.append("## Status")
    L.append("")
    status_rows = [
        ("First operating day", f"{days[0]:%Y-%m-%d}" if days else "none yet"),
        ("Operating days with a sheet", str(len(days))),
        ("Settled days", str(len(settled_days))),
        (
            "Consecutive clean days",
            f"{streak} of 5 (scheduled run, sheet finished before the 05:00 ET close)",
        ),
        ("Model in use", f"models/{model_month}" if model_month else "none recorded"),
        (
            "Last run",
            (
                f"{last_run.iloc[0]['job']} for {last_run.iloc[0]['operating_day']}: "
                f"{last_run.iloc[0]['status']} at {last_run.iloc[0]['finished_et']} ET"
            )
            if not last_run.empty
            else "none",
        ),
        (
            "Settlement charge",
            f"${cfg.settlement_charge:.4f}/MWh on cleared MWh (NYISO Rate Schedule 1, virtual transactions)",
        ),
    ]
    L.append(_table(pd.DataFrame(status_rows, columns=["", ""])))
    L.append("")
    if not days:
        L.append(
            "No operating day has been bid yet. The bids workflow runs from 03:15 ET and commits "
            "`bids/YYYY-MM-DD.csv` for the next operating day; the results workflow records the "
            "day-ahead results at 11:30 ET and settles the day before."
        )
        L.append("")
    if stats:
        L.append("## Track record, settled days")
        L.append("")
        rows = [
            ("Days settled", str(stats["days"]), str(ref["window"]) if ref else ""),
            ("Net P&L", _money(stats["total_pnl"]), ""),
            ("Net at the ladder's $0.50 charge", _money(stats["pnl_ladder"]), ""),
            ("Gross P&L", _money(stats["total_gross"]), ""),
            ("Cleared MWh", f"{stats['total_mwh']:,.0f}", ""),
            (
                "Cleared MWh per day",
                f"{stats['mwh_per_day']:,.0f}",
                _num(ref["mwh_per_day"], "{:,.0f}") if ref else "",
            ),
            (
                "Net P&L per cleared MWh",
                _num(stats["pnl_per_mwh"]),
                _num(ref["pnl_per_mwh"]) if ref else "",
            ),
            ("Hit rate, cleared steps", _num(stats["hit_rate_steps"], "{:.0%}"), ""),
            (
                "Hit rate, active days",
                _num(stats["hit_rate_days"], "{:.0%}"),
                _num(ref["hit_rate_days"], "{:.0%}") if ref else "",
            ),
            (
                "Sharpe (annualised, sqrt 365)",
                _num(stats["sharpe"])
                if stats["days"] >= SHARPE_FROM_DAY
                else f"after {SHARPE_FROM_DAY} days ({stats['days']} so far)",
                _num(ref["sharpe"]) if ref else "",
            ),
            (
                "Max drawdown",
                _money(stats["max_drawdown"]),
                _money(ref["max_drawdown"]) if ref else "",
            ),
            (
                "Worst day",
                f"{_money(stats['worst_day_pnl'])} ({pd.Timestamp(stats['worst_day']):%Y-%m-%d})",
                "",
            ),
            ("Tail events' share of P&L", _num(stats["tail_pnl_share"], "{:.0%}"), ""),
        ]
        L.append(
            _table(
                pd.DataFrame(
                    rows, columns=["", "live", "backtest, " + (ref["window"] if ref else "")]
                )
            )
        )
        L.append("")
        for p in figures:
            if p.name.startswith(("L1", "L2")):
                L.append(f"![{p.stem}](figures/{p.name})")
                L.append("")
    if days:
        L.append("## Day by day")
        L.append("")
        show = track.copy()
        show["day"] = show["day"].dt.strftime("%Y-%m-%d")
        show["before_close"] = np.where(show["before_close"], "yes", "no")
        for c in ("mw_offered", "mwh"):
            show[c] = show[c].map(lambda v: "" if pd.isna(v) else f"{v:,.0f}")
        for c in ("pnl_gross", "charges", "pnl", "pnl_ladder"):
            show[c] = show[c].map(_money)
        show["hit_rate_steps"] = show["hit_rate_steps"].map(lambda v: _num(v, "{:.0%}"))
        show["coverage90"] = show["coverage90"].map(lambda v: _num(v, "{:.0%}"))
        show["n_cleared"] = show["n_cleared"].map(lambda v: "" if pd.isna(v) else f"{int(v)}")
        show = show[
            [
                "day",
                "status",
                "before_close",
                "model_month",
                "n_bids",
                "mw_offered",
                "n_cleared",
                "mwh",
                "pnl_gross",
                "charges",
                "pnl",
                "pnl_ladder",
                "hit_rate_steps",
                "coverage90",
            ]
        ].rename(
            columns={
                "before_close": "before close",
                "model_month": "model",
                "n_bids": "steps",
                "mw_offered": "MW offered",
                "n_cleared": "cleared",
                "mwh": "MWh",
                "pnl_gross": "gross",
                "pnl": "net",
                "pnl_ladder": "net at $0.50",
                "hit_rate_steps": "hit rate",
                "coverage90": "RT inside 90% band",
            }
        )
        L.append(_table(show.sort_values("day", ascending=False)))
        L.append("")
    if not settled.empty:
        trades = settled[settled["cleared"].astype(str).eq("True")]
        if not trades.empty:
            L.append("## By zone and side, all settled days")
            L.append("")
            g = (
                trades.groupby(["zone", "side"])
                .agg(steps=("pnl", "size"), MWh=("mwh", "sum"), net=("pnl", "sum"))
                .reset_index()
            )
            g["per MWh"] = (g["net"] / g["MWh"]).map(_num)
            g["MWh"] = g["MWh"].map(lambda v: f"{v:,.0f}")
            g["net"] = g["net"].map(_money)
            L.append(_table(g))
            L.append("")
            for p in figures:
                if p.name.startswith("L3"):
                    L.append(f"![{p.stem}](figures/{p.name})")
                    L.append("")
    if not results.empty:
        cleared = results[results["cleared"].astype(str).eq("True")]
        if not cleared.empty:
            L.append("## Clearing: how far in the money, how much of the market")
            L.append("")
            itm = cleared["in_the_money"]
            itm_rows: list[tuple[str, str]] = [
                ("Cleared steps", f"{len(cleared):,}"),
                ("Within $1 of the DA", f"{(itm <= 1).mean():.0%}"),
                ("Within $2 of the DA", f"{(itm <= 2).mean():.0%}"),
                ("Within $5 of the DA", f"{(itm <= 5).mean():.0%}"),
                ("Median distance in the money", f"${itm.median():.2f}/MWh"),
            ]
            share = cleared["share_of_market"].dropna()
            if not share.empty:
                itm_rows.append(
                    (
                        "Our cleared MW as a share of the market's scheduled virtual MW on our side, median",
                        f"{share.median():.1%}",
                    )
                )
                itm_rows.append(("Same, maximum zone-hour", f"{share.max():.0%}"))
            L.append(_table(pd.DataFrame(itm_rows, columns=["", ""])))
            L.append("")
            L.append(
                "_Week 8 found that steps within $5 of the DA were 62% of the cleared steps and 13% "
                "of the P&L, and that a $1 price impact would take three quarters of the P&L. The "
                "desk is a price taker on paper; these two lines are what it would have to defend "
                "with real MW._"
            )
            L.append("")
    for p in figures:
        if p.name.startswith("L4"):
            L.append("## The latest settled day")
            L.append("")
            L.append(f"![{p.stem}](figures/{p.name})")
            L.append("")
    if not runs.empty:
        L.append("## Runs")
        L.append("")
        show = (
            runs.tail(15)
            .iloc[::-1][
                ["job", "operating_day", "started_et", "seconds", "status", "trigger", "detail"]
            ]
            .rename(columns={"operating_day": "operating day", "started_et": "started (ET)"})
        )
        L.append(_table(show))
        L.append("")
    L.append("## Files")
    L.append("")
    L.append(
        "`bids/YYYY-MM-DD.csv` the sheet (zone, hour, side, level, price, mw); "
        "`forecasts/` the quantiles behind it, with the DA and RT added when they post; "
        "`results/` the sheet against the DA; `settled/` the P&L on the hourly RT; "
        "`feeds/` what each feed had delivered when the sheet was built; "
        "`runs.csv` every job run; `track-record.csv` this page's daily table."
    )
    L.append("")
    return "\n".join(L)


def build_dashboard(paths: Paths, cfg: LiveConfig | None = None) -> Path:
    cfg = cfg or LiveConfig()
    track = track_record(paths)
    settled = load_settled(paths)
    results = load_results(paths)
    forecasts = load_forecasts(paths)
    runs = load_runs(paths)
    stats = summary(settled)
    ref = reference(paths.root)
    figures = make_figures(track, settled, forecasts, paths.figures)
    paths.live.mkdir(parents=True, exist_ok=True)
    track.to_csv(paths.track, index=False)
    paths.readme.write_text(render(paths, cfg, track, stats, ref, runs, settled, results, figures))
    return paths.readme
