"""Week 8: regime scoring, sensitivities, the tail bound, the configuration grid, the frozen ladder."""

import numpy as np
import pandas as pd
import pytest

from nyiso_desk.model.lgbm import shuffle_target
from nyiso_desk.sim import backtest as B
from nyiso_desk.sim import risk as R
from nyiso_desk.sim.ladder import Ladder, build_bids, load_ladder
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


def _pred(rows):
    out = []
    for r in rows:
        d = dict(Q)
        d.update(r)
        out.append(d)
    df = pd.DataFrame(out)
    df["interval_start"] = [et(f"{r['day']} {r['hour']:02d}:00") for r in rows]
    df["day"] = pd.to_datetime(df["day"])
    return df


def _year_of_days(zone="WEST", start="2022-01-01", n=400, seed=1):
    """One zone-hour a day with a random DA so every step clears somewhere."""
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n):
        day = (pd.Timestamp(start) + pd.Timedelta(days=i)).strftime("%Y-%m-%d")
        rows.append(
            {
                "zone": zone,
                "day": day,
                "hour": 12,
                "da": float(rng.uniform(0, 120)),
                "rt": float(rng.uniform(-10, 200)),
            }
        )
    return _pred(rows)


def test_score_uses_the_regime_calendar():
    pred = _year_of_days()
    settled = B.settle_bids(build_bids(pred, Ladder()), 0.5)
    everything = R.score(settled)
    assert everything["days"] == 400
    winter = R.score(settled, day_filter=lambda idx: idx.month.isin([12, 1, 2]))
    assert winter["days"] == 125  # Jan-Feb 2022, Dec 2022, Jan 2023, 1-4 Feb 2023
    window = R.score(settled, pd.Timestamp("2022-03-01"), pd.Timestamp("2022-03-31"))
    assert window["days"] == 31
    assert pd.isna(R.score(settled.iloc[0:0])["sharpe"])


def test_regime_table_has_the_plan_splits():
    pred = _year_of_days(n=30)
    settled = B.settle_bids(build_bids(pred, Ladder()), 0.5)
    t = R.regime_table(settled)
    names = list(t["regime"])
    assert names[0] == "all zones, all days"
    assert any("Elliott" in n for n in names) and any("CHPE" in n for n in names)
    assert t.iloc[0]["total_pnl"] == pytest.approx(settled["pnl"].sum())


def test_clearing_sensitivity_limits():
    pred = _year_of_days(n=60)
    ladder = Ladder()
    c = R.clearing_sensitivity(pred, ladder, deltas=(0.0, 1e9), slippages=(0.0, 1.0))
    base = B.settle_bids(build_bids(pred, ladder), 0.5)
    m = c[c["test"] == "marginal steps not cleared"].set_index("value")
    assert m.loc[0.0, "total_pnl"] == pytest.approx(base["pnl"].sum())
    assert m.loc[1e9, "share_of_cleared_affected"] == 1.0 and m.loc[1e9, "total_mwh"] == 0.0
    s = c[c["test"] == "clearing price worse by $"].set_index("value")
    assert s.loc[1.0, "total_pnl"] == pytest.approx(base["pnl"].sum() - base["mwh"].sum())


def test_charge_sensitivity_reprices_the_ladder():
    pred = _year_of_days(n=60)
    c = R.charge_sensitivity(pred, Ladder(), charges=(0.0, 5.0))
    assert c.loc[0, "clear_rate"] >= c.loc[1, "clear_rate"]  # a higher charge moves offers out


def test_tail_bound_budget_arithmetic():
    pred = _year_of_days(n=40)
    settled = B.settle_bids(build_bids(pred, Ladder()), 0.5)
    summary, daily = R.tail_bound(settled)
    t = settled[settled["cleared"]]
    assert daily["budget"].sum() == pytest.approx((t["cvar_mwh"] * t["mwh"]).sum())
    assert summary["net_pnl"] == pytest.approx(summary["inside_band_pnl"] + summary["tail_pnl"])
    loss_days = daily[daily["loss"] > 0]
    assert summary["loss_days"] == len(loss_days)
    assert (loss_days["ratio"] == loss_days["loss"] / loss_days["budget"]).all()


def test_configuration_grid_selects_once_on_the_development_window():
    pred = _year_of_days(n=200, start="2022-01-01")
    pred = pd.concat([pred, _year_of_days(n=100, start="2024-01-01", seed=2)], ignore_index=True)
    grid = R.configuration_grid(pred, min_mwh_per_day=0.0)
    assert len(grid) == 24
    assert grid["selected"].sum() == 1
    best = grid[grid["selected"]].iloc[0]
    assert best["dev_sharpe"] == grid["dev_sharpe"].max()
    assert isinstance(R.selected_ladder(grid), Ladder)
    strict = R.configuration_grid(pred, min_mwh_per_day=1e9)
    assert not strict["selected"].any()
    with pytest.raises(ValueError):
        R.selected_ladder(strict)


def test_shuffle_target_is_a_permutation():
    train = pd.DataFrame({"rt": np.arange(10.0), "x": np.arange(10)})
    out = shuffle_target(train, "rt", seed=3)
    assert sorted(out["rt"]) == list(train["rt"])
    assert list(out["rt"]) != list(train["rt"])
    assert list(train["rt"]) == list(np.arange(10.0))  # the input is untouched


def test_load_ladder_reads_desk_yaml(tmp_path):
    live = load_ladder()
    assert isinstance(live, Ladder) and live.supply_levels[0] >= 0.5
    cfg = tmp_path / "desk.yaml"
    cfg.write_text("ladder:\n  supply_levels: [0.9]\n  load_levels: []\n  budget: 100.0\n")
    custom = load_ladder(cfg)
    assert custom.supply_levels == (0.9,) and custom.load_levels == () and custom.budget == 100.0
    assert custom.charge == 0.5  # defaults fill the rest
    cfg.write_text("ladder:\n  nonsense: 1\n")
    with pytest.raises(KeyError):
        load_ladder(cfg)
