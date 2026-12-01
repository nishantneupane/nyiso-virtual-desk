"""Note B helpers on synthetic frames."""

import pandas as pd

from nyiso_desk.research import virtuals as V
from tests.conftest import et


def _frame(n=10, zone="N.Y.C."):
    hours = pd.date_range(et("2026-07-01 00:00"), periods=n, freq="h")
    dart = pd.Series(range(-n // 2, n - n // 2), dtype=float)  # -5 .. 4
    df = pd.DataFrame(
        {
            "interval_start": hours,
            "zone": zone,
            "vs_mw": 100.0,
            "vl_mw": 50.0,
            "bid_load_mw": 1000.0,
            "da": 50.0 + dart,
            "rt": 50.0,
        }
    )
    df["dart"] = df["da"] - df["rt"]
    df["vs_pnl"] = df["vs_mw"] * df["dart"]
    df["vl_pnl"] = -df["vl_mw"] * df["dart"]
    df["net_mw"] = df["vs_mw"] - df["vl_mw"] + df["dart"] * 10  # net supply rises with dart
    df["year"] = df["interval_start"].dt.year
    df["month"] = df["interval_start"].dt.month
    df["hour"] = df["interval_start"].dt.hour
    return df


def test_rates_follow_the_monitor_definitions():
    df = _frame()
    r = V.by_zone_year(df).iloc[0]
    assert r["vs_mw"] == 100.0 and r["vl_mw"] == 50.0
    # sum of dart over -5..4 is -5: VS loses 500, VL gains 250
    assert r["vs_pnl_musd"] == -500 / 1e6 and r["vl_pnl_musd"] == 250 / 1e6
    assert r["vs_profit"] == -500 / 1000 and r["vl_profit"] == 250 / 500
    assert r["profit_per_mwh"] == -250 / 1500
    assert r["p_vs_wins"] == 0.4 and r["p_vl_wins"] == 0.5


def test_by_year_merges_the_monitor_columns():
    df = _frame()
    df["year"] = 2025
    y = V.by_year(df)
    assert y.loc[0, "vs_mw_monitor"] == 1327 and y.loc[0, "vl_profit_monitor"] == 3.39


def test_convergence_percent_difference_uses_annual_means():
    prices = pd.DataFrame(
        {
            "zone": ["WEST"] * 4,
            "year": [2025] * 4,
            "da": [40.0, 60.0, 50.0, 50.0],
            "rt": [50.0, 50.0, 40.0, 60.0],
        }
    )
    prices["dart"] = prices["da"] - prices["rt"]
    c = V.convergence_by_zone_year(prices).iloc[0]
    assert c["pct_diff"] == 0.0 and c["abs_diff"] == 10.0 and c["p_da_gt_rt"] == 0.5


def test_net_position_quintiles_order_the_spread():
    q = V.net_position_vs_dart(_frame(n=20), bins=5)
    assert len(q) == 5 and q["hours"].tolist() == [4] * 5
    assert q["dart_mean"].is_monotonic_increasing
