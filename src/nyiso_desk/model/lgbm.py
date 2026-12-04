"""Monthly walk-forward LightGBM: one engine for the quantile price model and the load model.

For each test month M the model is fit on every panel row with day < first day of M (expanding
window from 2021), then predicts all of M. Hyperparameters are fixed a priori and never touched
after seeing a test month; the predictions of each month are written to their own parquet so a
long run resumes where it stopped.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from nyiso_desk.model.baselines import QUANTILES, qcol
from nyiso_desk.model.features import KEYS

PRICE_PARAMS = {
    "objective": "quantile",
    "learning_rate": 0.05,
    "num_leaves": 31,
    "min_data_in_leaf": 300,
    "feature_fraction": 0.8,
    "bagging_fraction": 0.7,
    "bagging_freq": 1,
    "lambda_l2": 5.0,
    "num_threads": 8,
    "verbose": -1,
    "seed": 7,
}
LOAD_PARAMS = {
    "objective": "regression",
    "learning_rate": 0.05,
    "num_leaves": 63,
    "min_data_in_leaf": 100,
    "feature_fraction": 0.9,
    "bagging_fraction": 0.8,
    "bagging_freq": 1,
    "lambda_l2": 1.0,
    "num_threads": 8,
    "verbose": -1,
    "seed": 7,
}
PRICE_ROUNDS = 300
LOAD_ROUNDS = 400
TRAIN_START = "2021-01-01"


def month_starts(first: str, last: str) -> list[pd.Timestamp]:
    return list(pd.date_range(pd.Timestamp(first), pd.Timestamp(last), freq="MS"))


def rearrange(q: np.ndarray) -> np.ndarray:
    """Sort predicted quantiles within each row so they cannot cross."""
    return np.sort(q, axis=1)


def _matrix(df: pd.DataFrame, features: list[str]) -> np.ndarray:
    return df[features].to_numpy(dtype=np.float32)


def fit_predict(
    train: pd.DataFrame,
    test: pd.DataFrame,
    features: list[str],
    target: str,
    params: dict,
    rounds: int,
    quantiles: tuple[float, ...] | None,
) -> tuple[np.ndarray, pd.Series]:
    """Fit one model per quantile (or one regression) and predict the test rows.

    Returns (predictions [n_test, n_models], gain importance of the median / only model).
    """
    import lightgbm as lgb

    cats = [i for i, f in enumerate(features) if f == "zone_id"]
    ds = lgb.Dataset(
        _matrix(train, features),
        train[target].to_numpy(dtype=np.float32),
        feature_name=features,
        categorical_feature=cats,
        free_raw_data=False,
    )
    x_test = _matrix(test, features)
    alphas = list(quantiles) if quantiles else [None]
    preds = np.empty((len(test), len(alphas)), dtype=np.float64)
    importance = None
    for j, a in enumerate(alphas):
        p = dict(params)
        if a is not None:
            p["alpha"] = a
        booster = lgb.train(p, ds, num_boost_round=rounds)
        preds[:, j] = booster.predict(x_test)
        if a is None or abs(a - 0.5) < 1e-9:
            importance = pd.Series(booster.feature_importance("gain"), index=features)
    if quantiles:
        preds = rearrange(preds)
    return preds, importance


def shuffle_target(train: pd.DataFrame, target: str, seed: int) -> pd.DataFrame:
    """A copy of the training frame with the target column randomly permuted across rows."""
    rng = np.random.default_rng(seed)
    return train.assign(**{target: rng.permutation(train[target].to_numpy())})


def walk_forward(
    panel: pd.DataFrame,
    features: list[str],
    target: str,
    out_dir: Path,
    params: dict,
    rounds: int,
    quantiles: tuple[float, ...] | None = QUANTILES,
    first_test: str = "2022-01-01",
    last_test: str = "2026-11-01",
    train_start: str = TRAIN_START,
    carry: tuple[str, ...] = ("rt", "da"),
    resume: bool = True,
    log=None,
    shuffle_seed: int | None = None,
) -> pd.DataFrame:
    """Monthly expanding-window walk-forward. Returns every month's predictions concatenated.

    `shuffle_seed` permutes the training target before every fit (the test target is left
    alone for scoring). That is the leakage test: a pipeline whose features carry the target
    keeps its skill with a shuffled target; an honest one loses all of it.
    """
    log = log or (lambda *_: None)
    out_dir.mkdir(parents=True, exist_ok=True)
    cols = [qcol(q) for q in quantiles] if quantiles else ["pred"]
    keep = [c for c in KEYS + [target] + list(carry) if c in panel.columns]
    keep = list(dict.fromkeys(keep))
    usable = panel[panel[target].notna()]
    frames = []
    for m in month_starts(first_test, last_test):
        path = out_dir / f"{m:%Y-%m}.parquet"
        if resume and path.exists():
            frames.append(pd.read_parquet(path))
            continue
        m_end = m + pd.offsets.MonthBegin(1)
        train = usable[(usable["day"] >= pd.Timestamp(train_start)) & (usable["day"] < m)]
        test = panel[(panel["day"] >= m) & (panel["day"] < m_end)]
        if train.empty or test.empty:
            continue
        if shuffle_seed is not None:
            train = shuffle_target(train, target, shuffle_seed)
        t0 = pd.Timestamp.now()
        preds, importance = fit_predict(train, test, features, target, params, rounds, quantiles)
        out = test[keep].copy()
        for j, c in enumerate(cols):
            out[c] = preds[:, j]
        out.to_parquet(path, index=False)
        if importance is not None:
            importance.rename("gain").to_csv(out_dir / f"importance-{m:%Y-%m}.csv")
        frames.append(out)
        secs = (pd.Timestamp.now() - t0).total_seconds()
        log(f"{m:%Y-%m}: trained on {len(train):,} rows, predicted {len(test):,} in {secs:.0f}s")
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def read_predictions(out_dir: Path) -> pd.DataFrame:
    files = sorted(p for p in out_dir.glob("????-??.parquet"))
    return (
        pd.concat([pd.read_parquet(p) for p in files], ignore_index=True)
        if files
        else pd.DataFrame()
    )


def with_own_load(panel: pd.DataFrame, load_dir: Path) -> pd.DataFrame:
    """Attach the walk-forward own load forecast (and its gap to NYISO's) as price features."""
    pred = read_predictions(load_dir)
    if pred.empty:
        return panel
    pred = pred[["zone", "day", "hour", "pred"]].rename(columns={"pred": "own_lf"})
    out = panel.merge(pred, on=["zone", "day", "hour"], how="left")
    out["own_minus_lf"] = out["own_lf"] - out["lf"]
    return out


def read_importance(out_dir: Path) -> pd.DataFrame:
    """Mean share of gain per feature across the monthly models."""
    files = sorted(out_dir.glob("importance-*.csv"))
    if not files:
        return pd.DataFrame()
    parts = []
    for p in files:
        s = pd.read_csv(p, index_col=0)["gain"]
        parts.append((s / s.sum()).rename(p.stem.replace("importance-", "")))
    df = pd.concat(parts, axis=1)
    return (
        df.mean(axis=1)
        .rename("gain_share")
        .sort_values(ascending=False)
        .reset_index()
        .rename(columns={"index": "feature"})
    )
