"""Week 7: the ladder, CVaR sizing, clearing and settlement, the P&L scores."""

import math

import numpy as np
import pandas as pd
import pytest

from nyiso_desk import settle
from nyiso_desk.sim import backtest as B
from nyiso_desk.sim.ladder import (
    BID_COLUMNS,
    LN2,
    Ladder,
    bid_file,
    build_bids,
    tail_mean_lower,
    tail_mean_upper,
)
from tests.conftest import et

Q = {
    "q05": 10.0,
    "q10": 15.0,
    "q25": 25.0,
    "q40": 35.0,
    "q50": 40.0,
    "q60": 45.0,
    "q75": 55.0,
    "q90": 70.0,
    "q95": 80.0,
}


def _pred(rows: list[dict]) -> pd.DataFrame:
    out = []
    for r in rows:
        d = dict(Q)
        d.update(r)
        out.append(d)
    df = pd.DataFrame(out)
    df["interval_start"] = [et(f"{r['day']} {r['hour']:02d}:00") for r in rows]
    return df


def test_ladder_prices_bracket_the_median():
    pred = _pred([{"zone": "N.Y.C.", "day": "2026-07-01", "hour": 17, "da": 60.0, "rt": 50.0}])
    bids = build_bids(pred, Ladder())
    assert len(bids) == 6
    vs = bids[bids["side"] == "VS"].sort_values("level")
    vl = bids[bids["side"] == "VL"].sort_values("level", ascending=False)
    assert list(vs["level"]) == [0.6, 0.75, 0.9]
    assert list(vs["price"]) == [45.5, 55.5, 70.5]  # quantile plus the charge
    assert list(vl["level"]) == [0.4, 0.25, 0.1]
    assert list(vl["price"]) == [34.5, 24.5, 14.5]  # quantile minus the charge
    assert vs["price"].is_monotonic_increasing and vl["price"].is_monotonic_decreasing


def test_missing_quantile_is_an_error():
    pred = _pred([{"zone": "WEST", "day": "2026-07-01", "hour": 3, "da": 30.0, "rt": 30.0}])
    with pytest.raises(KeyError):
        build_bids(pred.drop(columns=["q75"]), Ladder())


def test_cvar_sizing_caps_calm_hours_and_shrinks_fat_tails():
    ladder = Ladder(budget=250.0, mw_cap=5.0, mw_floor=1.0)
    calm = _pred([{"zone": "WEST", "day": "2026-07-01", "hour": 3, "da": 30.0, "rt": 30.0}])
    b = build_bids(calm, ladder)
    vs60 = b[(b["side"] == "VS") & (b["level"] == 0.6)].iloc[0]
    assert vs60["cvar_mwh"] == pytest.approx(80 + 10 / LN2 - 45)
    assert vs60["mw"] == 5.0  # 250 / 49.4 = 5.06, capped
    moderate = _pred(
        [
            {
                "zone": "WEST",
                "day": "2026-07-01",
                "hour": 17,
                "da": 30.0,
                "rt": 30.0,
                "q90": 100.0,
                "q95": 140.0,
            }
        ]
    )
    b = build_bids(moderate, ladder)
    vs60 = b[(b["side"] == "VS") & (b["level"] == 0.6)].iloc[0]
    assert vs60["mw"] == pytest.approx(1.6)  # 250 / 152.7 = 1.64, floored to the 0.1 MW step
    wide = _pred(
        [
            {
                "zone": "WEST",
                "day": "2026-07-01",
                "hour": 17,
                "da": 30.0,
                "rt": 30.0,
                "q90": 200.0,
                "q95": 400.0,
            }
        ]
    )
    b = build_bids(wide, ladder)
    assert not ((b["side"] == "VS") & (b["level"] == 0.6)).any()  # 0.39 MW is under the floor
    vl40 = b[(b["side"] == "VL") & (b["level"] == 0.4)].iloc[0]
    assert vl40["mw"] == 5.0  # the lower tail is unchanged
    assert tail_mean_upper(pd.Series([70.0]), pd.Series([80.0])).iloc[0] == pytest.approx(
        80 + 10 / LN2
    )
    assert tail_mean_lower(pd.Series([10.0]), pd.Series([15.0])).iloc[0] == pytest.approx(
        10 - 5 / LN2
    )


def test_settlement_matches_the_scalar_reference():
    rng = np.random.default_rng(3)
    rows = []
    for i in range(60):
        rows.append(
            {
                "zone": "N.Y.C.",
                "day": "2026-07-01",
                "hour": i % 24,
                "da": float(rng.uniform(0, 120)),
                "rt": float(rng.uniform(-20, 300)),
            }
        )
    settled = B.settle_bids(build_bids(_pred(rows), Ladder()), charge=0.5)
    for _, r in settled.iterrows():
        ref = settle.settle(r["side"], r["mw"], r["price"], r["da"], r["rt"], uplift_per_mwh=0.5)
        assert bool(r["cleared"]) == ref["cleared"]
        assert r["mwh"] == ref["mwh"]
        assert r["pnl"] == pytest.approx(ref["pnl"])
    assert settle.clears("VS", 40.0, 45.0) and not settle.clears("VL", 40.0, 45.0)
    with pytest.raises(ValueError):
        settle.clears("XX", 1.0, 1.0)


def test_only_one_side_can_clear_in_a_zone_hour():
    rows = [
        {"zone": "WEST", "day": "2026-07-01", "hour": h, "da": float(da), "rt": 40.0}
        for h, da in enumerate(range(0, 120, 5))
    ]
    settled = B.settle_bids(build_bids(_pred(rows), Ladder()), charge=0.5)
    sides = settled[settled["cleared"]].groupby("hour")["side"].nunique()
    assert (sides <= 1).all()
    assert set(settled.loc[settled["cleared"] & (settled["da"] >= 80), "side"]) == {"VS"}
    assert set(settled.loc[settled["cleared"] & (settled["da"] <= 10), "side"]) == {"VL"}


def test_tail_flag_marks_outcomes_outside_the_band():
    rows = [
        {"zone": "WEST", "day": "2026-07-01", "hour": 1, "da": 50.0, "rt": 90.0},
        {"zone": "WEST", "day": "2026-07-01", "hour": 2, "da": 50.0, "rt": 60.0},
        {"zone": "WEST", "day": "2026-07-01", "hour": 3, "da": 50.0, "rt": 5.0},
    ]
    settled = B.settle_bids(build_bids(_pred(rows), Ladder()), charge=0.5)
    by_hour = settled.groupby("hour")["tail"].first()
    assert bool(by_hour[1]) and not bool(by_hour[2]) and bool(by_hour[3])
    assert set(settled["outcome"]) == {"tail event", "inside the 90% band"}


def _settled_with_daily_pnl(pnls: list[float]) -> pd.DataFrame:
    """One always-clearing 1 MW supply step per day with the given net P&L."""
    rows = []
    for i, p in enumerate(pnls):
        day = (pd.Timestamp("2026-01-01") + pd.Timedelta(days=i)).strftime("%Y-%m-%d")
        rows.append({"zone": "WEST", "day": day, "hour": 12, "da": 50.0 + p + 0.5, "rt": 50.0})
    pred = _pred(rows)
    bids = build_bids(pred, Ladder(supply_levels=(0.6,), load_levels=()))
    bids["price"] = 0.0  # always clears
    bids["mw"] = 1.0
    return B.settle_bids(bids, charge=0.5)


def test_metrics_on_a_known_series():
    pnls = [10.0, -5.0, 20.0, -30.0, 15.0]
    settled = _settled_with_daily_pnl(pnls)
    daily = B.daily_pnl(settled)
    assert list(daily["pnl"].round(6)) == pnls
    m = B.metrics(daily, settled)
    assert m["total_pnl"] == pytest.approx(10.0)
    assert m["total_mwh"] == 5.0 and m["pnl_per_mwh"] == pytest.approx(2.0)
    assert m["max_drawdown"] == pytest.approx(30.0)  # peak 25 after day 3, trough -5 after day 4
    assert m["drawdown_days"] == 1
    assert pd.isna(m["drawdown_recovered"])
    assert m["worst_day"] == pd.Timestamp("2026-01-04") and m["worst_day_pnl"] == -30.0
    assert m["hit_rate_days"] == pytest.approx(3 / 5)
    s = pd.Series(pnls)
    assert m["sharpe"] == pytest.approx(s.mean() / s.std(ddof=1) * np.sqrt(365))


def test_daily_pnl_counts_days_with_nothing_cleared():
    settled = _settled_with_daily_pnl([10.0, 20.0])
    settled.loc[settled["day"] == "2026-01-02", "day"] = "2026-01-04"
    daily = B.daily_pnl(settled)
    assert len(daily) == 4 and daily["pnl"].iloc[1] == 0.0 and daily["pnl"].iloc[2] == 0.0


def test_attribution_and_adverse_selection_shapes():
    rows = [
        {"zone": "WEST", "day": "2026-07-01", "hour": h, "da": float(da), "rt": 40.0}
        for h, da in enumerate(range(0, 120, 5))
    ]
    settled = B.settle_bids(build_bids(_pred(rows), Ladder()), charge=0.5)
    by_side = B.attribution(settled, ["side"])
    assert set(by_side["side"]) == {"VS", "VL"}
    assert by_side["pnl_share"].sum() == pytest.approx(1.0)
    ad = B.adverse_selection(settled)
    assert len(ad) == 6
    vs90 = ad[(ad["side"] == "VS") & (ad["level"] == 0.9)].iloc[0]
    assert vs90["nominal_p_in_money"] == 0.9
    assert vs90["realised_p_in_money"] == 1.0  # RT was 40 under every DA that let the step in


def test_hourly_integrated_weights_by_duration():
    start = et("2026-07-15 17:00")
    ts = list(pd.date_range(start, periods=12, freq="5min")) + [et("2026-07-15 17:57")]
    rt5 = pd.DataFrame({"interval_start": ts, "node_id": 61761, "lmp": [100.0] * 12 + [1000.0]})
    out = settle.hourly_integrated_from_5min(rt5)
    assert len(out) == 1 and out.loc[0, "n_rt_intervals"] == 13
    # eleven full intervals at 100, 17:55 cut to 120 s at 100, 17:57 runs 180 s at 1000
    assert out.loc[0, "rt_lmp"] == pytest.approx((3300 * 100 + 120 * 100 + 180 * 1000) / 3600)
    assert settle.hourly_mean_from_5min(rt5).loc[0, "rt_lmp"] == pytest.approx(2200 / 13)


def test_bid_file_has_the_live_format():
    rows = [
        {"zone": "WEST", "day": "2026-07-01", "hour": 1, "da": 50.0, "rt": 40.0},
        {"zone": "WEST", "day": "2026-07-02", "hour": 1, "da": 50.0, "rt": 40.0},
    ]
    sheet = bid_file(build_bids(_pred(rows), Ladder()), "2026-07-02")
    assert list(sheet.columns) == BID_COLUMNS
    assert len(sheet) == 6
    assert (sheet["mw"] * 10 == (sheet["mw"] * 10).round()).all()


def test_metrics_with_no_losing_day_report_a_plain_zero_drawdown():
    settled = _settled_with_daily_pnl([10.0, 5.0, 20.0])
    m = B.metrics(B.daily_pnl(settled), settled)
    assert m["max_drawdown"] == 0.0
    assert math.copysign(1.0, m["max_drawdown"]) == 1.0  # not -0.0, which formats as "$-0"
    assert f"${m['max_drawdown']:,.0f}" == "$0"
