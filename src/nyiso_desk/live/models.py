"""The live models: the month's boosters, fit locally on the full panel, committed, loaded daily.

Week 6's walk-forward refit on the first of every month on all earlier rows. The live desk keeps
that rule. `train_month(panel, month)` fits the nine quantile boosters and the load booster for
month M on every panel row with day < M, with the Week 6 parameters, rounds and seed, so the
model that bids in M is the model the walk-forward would have scored on M. The boosters are
written as gzipped LightGBM text under models/YYYY-MM/ with a manifest that names the features
in order. The daily job loads the latest month at or before the operating day's month, predicts
the own load forecast first (it is a price feature), then the quantiles, and sorts them so they
cannot cross, exactly as `model.lgbm.fit_predict` did.

The full panel is 570,000 rows built from a 2.4 GB store that lives on one machine, so the refit
is a monthly local command (`desk live train`) and the daily job on the runner never trains.
"""

from __future__ import annotations

import gzip
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from nyiso_desk.model.baselines import QUANTILES, qcol
from nyiso_desk.model.features import KEYS, LOAD_MODEL_FEATURES, feature_columns
from nyiso_desk.model.lgbm import (
    LOAD_PARAMS,
    LOAD_ROUNDS,
    PRICE_PARAMS,
    PRICE_ROUNDS,
    TRAIN_START,
    rearrange,
)

MANIFEST = "manifest.json"
PRICE_FILE = "price_{q}.txt.gz"
LOAD_FILE = "load.txt.gz"
CARRY = ("da", "rt", "lf", "load_act")


def month_of(day) -> pd.Timestamp:
    """The first day of the month an operating day falls in (tz-naive midnight)."""
    d = pd.Timestamp(day)
    if d.tzinfo is not None:
        d = d.tz_localize(None)
    return d.normalize().replace(day=1)


def _dataset(train: pd.DataFrame, features: list[str], target: str):
    import lightgbm as lgb

    cats = [i for i, f in enumerate(features) if f == "zone_id"]
    return lgb.Dataset(
        train[features].to_numpy(dtype=np.float32),
        train[target].to_numpy(dtype=np.float32),
        feature_name=features,
        categorical_feature=cats,
        free_raw_data=False,
    )


def _write(booster, path: Path) -> None:
    path.write_bytes(gzip.compress(booster.model_to_string().encode()))


def _read(path: Path):
    import lightgbm as lgb

    return lgb.Booster(model_str=gzip.decompress(path.read_bytes()).decode())


def train_month(
    panel: pd.DataFrame,
    month,
    out_dir: Path,
    price_rounds: int = PRICE_ROUNDS,
    load_rounds: int = LOAD_ROUNDS,
    log=None,
) -> Path:
    """Fit the price quantile boosters and the load booster for `month` on every earlier row.

    `panel` is the point-in-time panel with the walk-forward own load forecast merged in
    (`own_lf`, `own_minus_lf`), as `desk model price` trains on. Returns the model folder.
    """
    import lightgbm as lgb

    log = log or (lambda *_: None)
    m = month_of(month)
    folder = Path(out_dir) / f"{m:%Y-%m}"
    folder.mkdir(parents=True, exist_ok=True)
    features = feature_columns(panel)
    day = pd.to_datetime(panel["day"])
    window = panel[(day >= pd.Timestamp(TRAIN_START)) & (day < m)]
    price_train = window[window["rt"].notna()]
    if price_train.empty:
        raise ValueError(f"no training rows before {m:%Y-%m-%d}")
    ds = _dataset(price_train, features, "rt")
    files: dict[str, str] = {}
    for a in QUANTILES:
        params = dict(PRICE_PARAMS)
        params["alpha"] = a
        t0 = pd.Timestamp.now()
        booster = lgb.train(params, ds, num_boost_round=price_rounds)
        name = PRICE_FILE.format(q=qcol(a))
        _write(booster, folder / name)
        files[qcol(a)] = name
        log(
            f"{m:%Y-%m} {qcol(a)}: {len(price_train):,} rows in {(pd.Timestamp.now() - t0).seconds}s"
        )
    load_train = window[window["load_act"].notna()]
    load_file = None
    if not load_train.empty:
        booster = lgb.train(
            dict(LOAD_PARAMS),
            _dataset(load_train, LOAD_MODEL_FEATURES, "load_act"),
            num_boost_round=load_rounds,
        )
        _write(booster, folder / LOAD_FILE)
        load_file = LOAD_FILE
        log(f"{m:%Y-%m} load: {len(load_train):,} rows")
    manifest = {
        "month": f"{m:%Y-%m}",
        "created_utc": pd.Timestamp.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "train_start": TRAIN_START,
        "train_last_day": f"{pd.to_datetime(price_train['day']).max():%Y-%m-%d}",
        "price_rows": len(price_train),
        "load_rows": len(load_train),
        "features": features,
        "load_features": LOAD_MODEL_FEATURES,
        "quantiles": list(QUANTILES),
        "price_params": PRICE_PARAMS,
        "price_rounds": price_rounds,
        "load_params": LOAD_PARAMS,
        "load_rounds": load_rounds,
        "lightgbm": lgb.__version__,
        "files": files,
        "load_file": load_file,
    }
    (folder / MANIFEST).write_text(json.dumps(manifest, indent=2) + "\n")
    return folder


@dataclass
class LiveModel:
    folder: Path
    manifest: dict
    price: dict
    load: Any | None

    @property
    def month(self) -> pd.Timestamp:
        return pd.Timestamp(self.manifest["month"] + "-01")

    @property
    def features(self) -> list[str]:
        return list(self.manifest["features"])

    @property
    def load_features(self) -> list[str]:
        return list(self.manifest["load_features"])

    @property
    def quantiles(self) -> tuple[float, ...]:
        return tuple(self.manifest["quantiles"])

    def with_own_load(self, panel: pd.DataFrame) -> pd.DataFrame:
        """The panel with the own load forecast and its gap to NYISO's added, as price features."""
        df = panel.copy()
        if self.load is not None and "own_lf" not in df.columns:
            df["own_lf"] = self.load.predict(df[self.load_features].to_numpy(dtype=np.float32))
            df["own_minus_lf"] = df["own_lf"] - df["lf"]
        return df

    def predict(self, panel: pd.DataFrame) -> pd.DataFrame:
        """Quantile forecasts for the panel rows, own load forecast first, sorted so they cannot cross."""
        df = self.with_own_load(panel)
        missing = [f for f in self.features if f not in df.columns]
        if missing:
            raise KeyError(f"live panel lacks model features {missing}")
        x = df[self.features].to_numpy(dtype=np.float32)
        q = np.column_stack([self.price[qcol(a)].predict(x) for a in self.quantiles])
        q = rearrange(q)
        keep = [c for c in KEYS + list(CARRY) + ["own_lf"] if c in df.columns]
        out = df[keep].copy()
        for j, a in enumerate(self.quantiles):
            out[qcol(a)] = q[:, j]
        return out.reset_index(drop=True)


def available_months(models_dir: Path) -> list[pd.Timestamp]:
    out = []
    for p in sorted(Path(models_dir).glob("????-??")):
        if (p / MANIFEST).exists():
            out.append(pd.Timestamp(p.name + "-01"))
    return out


def load_model(models_dir: Path, day) -> LiveModel:
    """The latest committed month at or before the operating day's month."""
    months = [m for m in available_months(models_dir) if m <= month_of(day)]
    if not months:
        raise FileNotFoundError(
            f"no model in {models_dir} for {pd.Timestamp(day):%Y-%m} or earlier"
        )
    folder = Path(models_dir) / f"{months[-1]:%Y-%m}"
    manifest = json.loads((folder / MANIFEST).read_text())
    price = {q: _read(folder / name) for q, name in manifest["files"].items()}
    load = _read(folder / manifest["load_file"]) if manifest.get("load_file") else None
    return LiveModel(folder=folder, manifest=manifest, price=price, load=load)


def missing_features(panel: pd.DataFrame, features: list[str]) -> list[str]:
    """Model features that are absent from the panel or missing in every row."""
    return [f for f in features if f not in panel.columns or panel[f].isna().all()]
