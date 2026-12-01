"""Scoring the quantile forecasts: pinball loss, interval coverage, reliability, skill.

Pinball loss averaged over the quantile grid is the proper score for a set of quantiles (it is a
discrete CRPS); the median's absolute error and the 50% and 90% interval coverages are the
readable companions. Skill is 1 - pinball(model) / pinball(baseline).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from nyiso_desk.model.baselines import QUANTILES, hour_block, qcol
from nyiso_desk.research.dart import ZONE_ORDER


def pinball(y: np.ndarray, q: np.ndarray, alpha: float) -> np.ndarray:
    d = y - q
    return np.maximum(alpha * d, (alpha - 1.0) * d)


def score_rows(pred: pd.DataFrame, quantiles=QUANTILES, target: str = "rt") -> pd.DataFrame:
    """Per-row scores; rows with a missing target or missing quantiles are dropped."""
    qn = [qcol(q) for q in quantiles]
    df = pred.dropna(subset=[target] + qn).copy()
    y = df[target].to_numpy()
    losses = np.column_stack([pinball(y, df[c].to_numpy(), a) for c, a in zip(qn, quantiles)])
    df["pinball"] = losses.mean(axis=1)
    df["ae50"] = np.abs(y - df[qcol(0.5)].to_numpy())
    df["in90"] = ((y >= df[qcol(0.05)]) & (y <= df[qcol(0.95)])).astype(float)
    df["in50"] = ((y >= df[qcol(0.25)]) & (y <= df[qcol(0.75)])).astype(float)
    df["width90"] = df[qcol(0.95)] - df[qcol(0.05)]
    df["year"] = df["day"].dt.year
    df["block"] = hour_block(df["hour"])
    return df


def summarize(scored: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    g = scored.groupby(by, sort=True)
    return g.agg(
        n=("pinball", "size"),
        pinball=("pinball", "mean"),
        mae50=("ae50", "mean"),
        cov90=("in90", "mean"),
        cov50=("in50", "mean"),
        width90=("width90", "mean"),
    ).reset_index()


def reliability(
    pred: pd.DataFrame, quantiles=QUANTILES, by: list[str] | None = None, target: str = "rt"
) -> pd.DataFrame:
    """Empirical share of outcomes at or below each predicted quantile."""
    qn = [qcol(q) for q in quantiles]
    df = pred.dropna(subset=[target] + qn)
    rows = []
    groups = df.groupby(by) if by else [((), df)]
    for key, g in groups:
        key = key if isinstance(key, tuple) else (key,)
        for c, a in zip(qn, quantiles):
            rows.append(
                dict(zip(by or [], key))
                | {"nominal": a, "empirical": (g[target] <= g[c]).mean(), "n": len(g)}
            )
    return pd.DataFrame(rows)


def compare(model: pd.DataFrame, baselines: dict[str, pd.DataFrame], by: list[str]) -> pd.DataFrame:
    """Pinball of the model and each baseline on the same rows, with skill against each."""
    keys = ["zone", "day", "hour"]
    base = model[keys + ["pinball", "ae50", "in90", "in50"]].rename(
        columns={
            "pinball": "pinball_model",
            "ae50": "mae50_model",
            "in90": "cov90_model",
            "in50": "cov50_model",
        }
    )
    for name, b in baselines.items():
        base = base.merge(
            b[keys + ["pinball", "ae50"]].rename(
                columns={"pinball": f"pinball_{name}", "ae50": f"mae50_{name}"}
            ),
            on=keys,
            how="inner",
        )
    base["year"] = base["day"].dt.year
    base["block"] = hour_block(base["hour"])
    base["month"] = base["day"].dt.to_period("M").dt.to_timestamp()
    agg = {c: (c, "mean") for c in base.columns if c.startswith(("pinball_", "mae50_", "cov"))}
    out = base.groupby(by).agg(n=("pinball_model", "size"), **agg).reset_index()
    for name in baselines:
        out[f"skill_vs_{name}"] = 1 - out["pinball_model"] / out[f"pinball_{name}"]
    return out


def load_scores(pred_load: pd.DataFrame, panel: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    """Own zonal load forecast against NYISO's pre-close vintage and same-hour-last-week."""
    keys = ["zone", "day", "hour"]
    df = pred_load[keys + ["load_act", "pred"]].merge(
        panel[keys + ["lf", "load_lag7"]], on=keys, how="left"
    )
    df = df.dropna(subset=["load_act", "pred", "lf"])
    df["year"] = df["day"].dt.year
    df["block"] = hour_block(df["hour"])
    for name, col in (("own", "pred"), ("nyiso", "lf"), ("last_week", "load_lag7")):
        df[f"ae_{name}"] = (df[col] - df["load_act"]).abs()
        df[f"ape_{name}"] = df[f"ae_{name}"] / df["load_act"].abs()
        df[f"bias_{name}"] = df[col] - df["load_act"]
    agg = {c: (c, "mean") for c in df.columns if c.startswith(("ae_", "ape_", "bias_"))}
    return df.groupby(by).agg(n=("pred", "size"), **agg).reset_index()


# -- figures -------------------------------------------------------------------------------------
def make_figures(
    model: pd.DataFrame,
    baselines: dict[str, pd.DataFrame],
    importance: pd.DataFrame,
    load_by_zone: pd.DataFrame,
    out_dir: Path,
    example_day: str = "2026-07-01",
    example_zone: str = "N.Y.C.",
) -> list[Path]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(
        {"figure.dpi": 150, "axes.spines.top": False, "axes.spines.right": False, "font.size": 9}
    )
    paths: list[Path] = []
    names = list(baselines)
    colors = {
        "model": "black",
        "persistence": "tab:blue",
        "last_week": "tab:orange",
        "seasonal": "tab:green",
        "da_lag1": "tab:red",
    }

    # 1. Pinball by zone: model against every baseline
    cz = compare(model, baselines, ["zone"]).set_index("zone").reindex(ZONE_ORDER)
    fig, ax = plt.subplots(figsize=(11, 4))
    x = np.arange(len(cz))
    w = 0.16
    for i, name in enumerate(["model"] + names):
        ax.bar(x + (i - 2) * w, cz[f"pinball_{name}"], w, label=name, color=colors[name])
    ax.set_xticks(x)
    ax.set_xticklabels(cz.index, rotation=0)
    ax.set_ylabel("mean pinball loss over 9 quantiles, USD/MWh")
    ax.set_title("Out-of-sample 2022-2026: the quantile model against four honest baselines")
    ax.legend(fontsize=8, ncol=5)
    p = out_dir / "W6-1-pinball-by-zone.png"
    fig.savefig(p, bbox_inches="tight")
    plt.close(fig)
    paths.append(p)

    # 2. Reliability: nominal against empirical, by year
    rel = reliability(model, by=["year"])
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for year, g in rel.groupby("year"):
        axes[0].plot(g["nominal"], g["empirical"], marker="o", ms=3, label=str(year))
    axes[0].plot([0, 1], [0, 1], color="grey", lw=0.8, ls="--")
    axes[0].set_xlabel("nominal quantile")
    axes[0].set_ylabel("share of RT outcomes at or below it")
    axes[0].set_title("Reliability by year")
    axes[0].legend(fontsize=7)
    relz = reliability(model, by=["zone"])
    for zone, g in relz.groupby("zone"):
        axes[1].plot(g["nominal"], g["empirical"] - g["nominal"], marker=".", ms=3, label=zone)
    axes[1].axhline(0, color="grey", lw=0.8, ls="--")
    axes[1].set_xlabel("nominal quantile")
    axes[1].set_ylabel("empirical minus nominal")
    axes[1].set_title("Miscalibration by zone")
    axes[1].legend(fontsize=6, ncol=2)
    p = out_dir / "W6-2-reliability.png"
    fig.savefig(p, bbox_inches="tight")
    plt.close(fig)
    paths.append(p)

    # 3. Monthly pinball: model against the best baseline each month, all zones
    cm = compare(model, baselines, ["month"]).set_index("month")
    fig, ax = plt.subplots(figsize=(11, 4))
    for name in ["model"] + names:
        ax.plot(
            cm.index,
            cm[f"pinball_{name}"],
            label=name,
            color=colors[name],
            lw=1.6 if name == "model" else 0.9,
        )
    ax.set_yscale("log")
    ax.set_ylabel("mean pinball loss, USD/MWh (log)")
    ax.set_title("Monthly out-of-sample pinball loss, all zones")
    ax.legend(fontsize=8, ncol=5)
    p = out_dir / "W6-3-monthly-pinball.png"
    fig.savefig(p, bbox_inches="tight")
    plt.close(fig)
    paths.append(p)

    # 4. Hour of day: skill against the best baseline, with the 13:00-19:00 window marked
    ch = compare(model, baselines, ["hour"]).set_index("hour")
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for name in ["model"] + names:
        axes[0].plot(
            ch.index,
            ch[f"pinball_{name}"],
            label=name,
            color=colors[name],
            lw=1.6 if name == "model" else 0.9,
        )
    axes[0].axvspan(13, 19, color="gold", alpha=0.15)
    axes[0].set_xlabel("hour beginning (ET)")
    axes[0].set_ylabel("mean pinball loss, USD/MWh")
    axes[0].set_title("By hour of day, all zones 2022-2026")
    axes[0].legend(fontsize=7, ncol=2)
    best = ch[[f"pinball_{n}" for n in names]].min(axis=1)
    axes[1].bar(ch.index, 1 - ch["pinball_model"] / best, color="black")
    axes[1].axvspan(12.5, 19.5, color="gold", alpha=0.15)
    axes[1].axhline(0, color="grey", lw=0.8)
    axes[1].set_xlabel("hour beginning (ET)")
    axes[1].set_ylabel("skill against the best baseline of that hour")
    axes[1].set_title("Skill by hour")
    p = out_dir / "W6-4-hour-of-day.png"
    fig.savefig(p, bbox_inches="tight")
    plt.close(fig)
    paths.append(p)

    # 5. Feature importance (median model, mean gain share across months)
    if not importance.empty:
        top = importance.head(25).iloc[::-1]
        fig, ax = plt.subplots(figsize=(7, 6))
        ax.barh(top["feature"], top["gain_share"], color="tab:blue")
        ax.set_xlabel("share of split gain, median model, mean over 59 monthly fits")
        ax.set_title("What the median model uses")
        p = out_dir / "W6-5-importance.png"
        fig.savefig(p, bbox_inches="tight")
        plt.close(fig)
        paths.append(p)

    # 6. Load forecast: own against NYISO, MAPE by zone
    if not load_by_zone.empty:
        lz = load_by_zone.set_index("zone").reindex(ZONE_ORDER)
        fig, ax = plt.subplots(figsize=(11, 4))
        x = np.arange(len(lz))
        for i, (name, color) in enumerate(
            (("nyiso", "tab:red"), ("own", "black"), ("last_week", "tab:orange"))
        ):
            ax.bar(x + (i - 1) * 0.27, 100 * lz[f"ape_{name}"], 0.27, label=name, color=color)
        ax.set_xticks(x)
        ax.set_xticklabels(lz.index)
        ax.set_ylabel("mean absolute percentage error, %")
        ax.set_title(
            "Zonal load forecast for D made before 05:00 on D-1: NYISO's file against our weather model"
        )
        ax.legend(fontsize=8)
        p = out_dir / "W6-6-load-mape.png"
        fig.savefig(p, bbox_inches="tight")
        plt.close(fig)
        paths.append(p)

    # 7. One day as a fan chart
    ex = model[(model["zone"] == example_zone) & (model["day"] == pd.Timestamp(example_day))]
    if not ex.empty:
        ex = ex.sort_values("hour")
        fig, ax = plt.subplots(figsize=(11, 4))
        for lo, hi, alpha in ((0.05, 0.95, 0.15), (0.10, 0.90, 0.2), (0.25, 0.75, 0.3)):
            ax.fill_between(
                ex["hour"],
                ex[qcol(lo)],
                ex[qcol(hi)],
                color="tab:blue",
                alpha=alpha,
                lw=0,
                label=f"q{int(lo * 100)}-q{int(hi * 100)}",
            )
        ax.plot(ex["hour"], ex[qcol(0.5)], color="tab:blue", lw=1.2, label="median")
        ax.plot(ex["hour"], ex["rt"], color="black", lw=1.4, marker=".", label="RT (outcome)")
        if "da" in ex:
            ax.plot(ex["hour"], ex["da"], color="tab:red", lw=1.0, ls="--", label="DA (outcome)")
        ax.set_xlabel("hour beginning (ET)")
        ax.set_ylabel("USD/MWh")
        ax.set_title(
            f"{example_zone} {example_day}: quantiles issued before 05:00 on the day before"
        )
        ax.legend(fontsize=8, ncol=3)
        p = out_dir / f"W6-7-fan-{example_day}.png"
        fig.savefig(p, bbox_inches="tight")
        plt.close(fig)
        paths.append(p)
    return paths
