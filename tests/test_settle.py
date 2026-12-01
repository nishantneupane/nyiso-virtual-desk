import pandas as pd

from nyiso_desk import settle
from tests.conftest import et


def test_inc_and_dec_clearing_and_pnl():
    assert settle.clears("INC", price=40.0, da_lmp=45.0)
    assert not settle.clears("INC", price=40.0, da_lmp=39.0)
    assert settle.clears("DEC", price=40.0, da_lmp=35.0)
    assert not settle.clears("DEC", price=40.0, da_lmp=41.0)
    inc = settle.settle("INC", mw=10, price=40.0, da_lmp=45.0, rt_lmp=30.0, uplift_per_mwh=0.5)
    assert inc["cleared"] and inc["pnl"] == 10 * (45.0 - 30.0 - 0.5)
    dec = settle.settle("DEC", mw=10, price=40.0, da_lmp=35.0, rt_lmp=60.0, uplift_per_mwh=0.5)
    assert dec["cleared"] and dec["pnl"] == 10 * (60.0 - 35.0 - 0.5)
    none = settle.settle("INC", mw=10, price=50.0, da_lmp=45.0, rt_lmp=30.0)
    assert not none["cleared"] and none["pnl"] == 0.0


def test_hourly_mean_from_5min():
    start = et("2026-07-15 17:00")
    rt5 = pd.DataFrame(
        {
            "interval_start": pd.date_range(start, periods=12, freq="5min"),
            "node_id": 51217,
            "lmp": [100.0] * 6 + [200.0] * 6,
        }
    )
    out = settle.hourly_mean_from_5min(rt5)
    assert len(out) == 1
    assert out.loc[0, "rt_lmp"] == 150.0
    assert out.loc[0, "n_rt_intervals"] == 12
