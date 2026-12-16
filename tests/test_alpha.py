"""Week 12: significance of the daily P&L and alpha over selling the premium blind."""

import math

import numpy as np
import pandas as pd
import pytest

from nyiso_desk.sim import alpha as A
from tests.conftest import et


def _days(n: int, start: str = "2024-01-01") -> pd.Series:
    return pd.Series(pd.date_range(start, periods=n, freq="D"))


def test_significance_of_a_clearly_positive_series_is_small():
    rng = np.random.default_rng(3)
    days = _days(400)
    pnl = pd.Series(rng.normal(300.0, 1000.0, len(days)))
    s = A.significance(pnl, days, "test", draws=2000)
    assert s["days"] == 400 and s["t_stat"] > 4
    assert s["p_normal"] < 0.001 and s["p_bootstrap_days"] < 0.01 and s["p_bootstrap_months"] < 0.05
    assert s["sharpe"] == pytest.approx(pnl.mean() / pnl.std(ddof=1) * math.sqrt(365))


def test_significance_of_noise_is_not_small_and_blocks_keep_months_whole():
    rng = np.random.default_rng(4)
    days = _days(366)
    half = rng.normal(0.0, 1000.0, len(days) // 2)
    pnl = pd.Series(np.concatenate([half, -half]))  # mean exactly zero by construction
    s = A.significance(pnl, days, "noise", draws=2000)
    assert 0.35 < s["p_bootstrap_days"] < 0.65 and 0.25 < s["p_bootstrap_months"] < 0.75
    assert abs(s["skew"]) < 0.5 and abs(s["kurtosis"]) < 1.0
    # a single catastrophic day is what the kurtosis is there to flag
    fat = pnl.copy()
    fat.iloc[100] = -60_000.0
    assert A.significance(fat, days, draws=200)["kurtosis"] > 50
    # eight days in one month: a month bootstrap has one block and is withheld
    week = A.significance(pnl.iloc[:8], days.iloc[:8], draws=200)
    assert math.isnan(week["p_bootstrap_months"]) and not math.isnan(week["p_bootstrap_days"])


def test_alpha_regression_recovers_the_intercept_and_slope():
    rng = np.random.default_rng(5)
    x = pd.Series(rng.normal(0.0, 2000.0, 1500))
    y = 500.0 + 1.5 * x + pd.Series(rng.normal(0.0, 300.0, 1500))
    a = A.alpha_regression(y, x, desk_mwh_per_day=1485.0, benchmark_mwh_per_day=264.0, draws=1000)
    assert a["alpha_daily"] == pytest.approx(500.0, abs=40.0)
    assert a["beta"] == pytest.approx(1.5, abs=0.02)
    assert a["alpha_annual"] == pytest.approx(a["alpha_daily"] * 365)
    assert a["beta_blind"] == pytest.approx(1485.0 / 264.0)
    assert a["p_alpha"] < 0.001 and a["alpha_t"] > 10


def test_alpha_of_a_scaled_benchmark_is_zero():
    rng = np.random.default_rng(6)
    x = pd.Series(rng.normal(100.0, 2000.0, 800))
    y = 3.0 * x
    a = A.alpha_regression(y, x, desk_mwh_per_day=792.0, benchmark_mwh_per_day=264.0, draws=500)
    assert a["alpha_daily"] == pytest.approx(0.0, abs=1e-6) and a["beta"] == pytest.approx(3.0)
    assert a["beta"] == pytest.approx(a["beta_blind"])


def test_premium_benchmark_sells_one_mw_in_every_zone_hour(store):
    rows_da, rows_rt = [], []
    for h in range(24):
        ts = et(f"2026-06-01 {h:02d}:00")
        for node_id, name in ((61752, "WEST"), (61761, "N.Y.C.")):
            base = {
                "interval_start": ts,
                "node_id": node_id,
                "node_name": name,
                "node_type": "ZONE",
                "energy": 0.0,
                "congestion": 0.0,
                "loss": 0.0,
            }
            rows_da.append({**base, "lmp": 30.0, "publish_time": et("2026-05-31 11:00")})
            rows_rt.append(
                {**base, "lmp": 30.0 - (2.0 if name == "WEST" else -1.0), "publish_time": ts}
            )
    store.upsert("lmp_da_hourly", pd.DataFrame(rows_da))
    store.upsert("lmp_rt_hourly", pd.DataFrame(rows_rt))
    b = A.premium_benchmark(store, "2026-06-01", "2026-06-01", charge=0.5)
    assert len(b) == 1 and b.loc[0, "zone_hours"] == 48
    # WEST earns 2 - 0.5 an hour, the city loses 1 + 0.5 an hour
    assert b.loc[0, "pnl"] == pytest.approx(24 * 1.5 - 24 * 1.5)
    assert b.loc[0, "day"] == pd.Timestamp("2026-06-01")


def test_run_merges_days_and_names_the_best_held_out_month():
    rng = np.random.default_rng(7)
    days = pd.date_range("2023-11-01", periods=200, freq="D")
    bench = pd.DataFrame({"day": days, "pnl": rng.normal(0, 500, 200), "zone_hours": 264})
    daily = pd.DataFrame({"day": days, "pnl": rng.normal(200, 800, 200), "mwh": 1500.0})
    daily.loc[daily["day"].dt.to_period("M") == pd.Period("2024-02"), "pnl"] += 5000.0
    res = A.run(daily, bench, draws=300)
    assert list(res["significance"]["window"]) == ["full", "held-out", "held-out ex 2024-02"]
    assert res["significance"].loc[0, "days"] == 200
    assert res["alpha"].loc[1, "days"] == (days >= "2024-01-01").sum()
    assert set(res["monthly"].columns) == {"month", "desk", "benchmark", "mwh"}
