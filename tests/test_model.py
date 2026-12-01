"""Week 6 models: the panel's point-in-time rules, baseline windows, scoring."""

import numpy as np
import pandas as pd
import pytest

from nyiso_desk import clock
from nyiso_desk.model import evaluate as E
from nyiso_desk.model.baselines import (
    QUANTILES,
    baseline_quantiles,
    hour_block,
    qcol,
    trailing_quantiles,
)
from nyiso_desk.model.features import build_panel, cutoff_sql, feature_columns
from nyiso_desk.model.lgbm import rearrange
from tests.conftest import et

NYC, WEST = 61761, 61752


@pytest.mark.parametrize("day", ["2026-07-15", "2026-03-08", "2026-11-01", "2026-03-09"])
def test_cutoff_sql_matches_clock(store, day):
    """The vectorized cutoff equals clock.da_close for every hour of DST and plain days."""
    hours = clock.operating_day_hours(day)
    store.con.register("_h", pd.DataFrame({"ts": hours.tz_convert("UTC")}))
    got = store.query(f"SELECT {cutoff_sql('ts')} AS c, {cutoff_sql('ts', 1)} AS c1 FROM _h")
    expect = clock.da_close(day).tz_convert("UTC")
    assert (pd.to_datetime(got["c"], utc=True) == expect).all()
    nxt = clock.da_close(pd.Timestamp(day) + pd.Timedelta(days=1)).tz_convert("UTC")
    assert (pd.to_datetime(got["c1"], utc=True) == nxt).all()


def _lmp(hours, node, name, lmp, publish):
    return pd.DataFrame(
        {
            "interval_start": hours,
            "node_id": node,
            "node_name": name,
            "node_type": "ZONE",
            "lmp": lmp,
            "energy": lmp,
            "congestion": 0.0,
            "loss": 0.0,
            "publish_time": publish,
        }
    )


@pytest.fixture
def small_store(store):
    """Three operating days of two zones with one trap per feed."""
    days = ["2026-07-13", "2026-07-14", "2026-07-15"]
    for i, d in enumerate(days):
        hours = clock.operating_day_hours(d)
        da_pub = clock.da_results(d)
        for node, name, base in ((NYC, "N.Y.C.", 50.0), (WEST, "WEST", 30.0)):
            store.upsert("lmp_da_hourly", _lmp(hours, node, name, base + i, da_pub))
            store.upsert(
                "lmp_rt_hourly",
                _lmp(hours, node, name, base + 10 * (i + 1), hours + pd.Timedelta(minutes=75)),
            )
    hours = clock.operating_day_hours("2026-07-15")
    # Load forecast for D: an early vintage, a legal one, and a trap after the close.
    for pub, val in (
        (et("2026-07-13 07:00"), 100.0),
        (et("2026-07-14 04:00"), 110.0),
        (et("2026-07-14 07:00"), 999.0),
    ):
        store.upsert(
            "load_forecast",
            pd.DataFrame(
                {"publish_time": pub, "interval_start": hours, "area": "N.Y.C.", "load_mw": val}
            ),
        )
    # DA constraint on D-1 (legal, posted 11:00 on D-2) and one on D (never legal for D).
    for d, fac, sp in (
        ("2026-07-14", "CENTRAL EAST - VC", 20.0),
        ("2026-07-15", "CENTRAL EAST - VC", 999.0),
    ):
        h = clock.operating_day_hours(d)
        store.upsert(
            "constraints_da_hourly",
            pd.DataFrame(
                {
                    "interval_start": h,
                    "monitored_facility": fac,
                    "contingency_facility": "BASE",
                    "shadow_price": -sp,
                    "publish_time": clock.da_results(d),
                }
            ),
        )
    # Weather: lead-2 vintage qualifies, lead-1 does not.
    for lead, val in ((2, 25.0), (1, -99.0)):
        store.upsert(
            "weather_forecast",
            pd.DataFrame(
                {
                    "publish_time": hours - pd.Timedelta(days=lead) + pd.Timedelta(hours=6),
                    "interval_start": hours,
                    "station": "NYC",
                    "variable": "temperature_2m",
                    "lead_days": lead,
                    "value": val,
                }
            ),
        )
    return store


def test_panel_point_in_time_rules(small_store):
    panel = build_panel(small_store, "2026-07-15", "2026-07-16")
    nyc = panel[panel["zone"] == "N.Y.C."].set_index("hour")
    assert len(nyc) == 24
    assert (nyc["lf"] == 110.0).all(), "the vintage after 05:00 on D-1 must not be used"
    assert (nyc["da_lag1"] == 51.0).all(), "yesterday's DA price, posted 11:00 on D-2"
    assert (nyc["rt_lag2"] == 60.0).all(), "RT of D-2, the last complete RT day"
    assert (nyc["rt_lag3"].isna()).all()
    assert (nyc["shadow_ce_lag1"] == 20.0).all(), "D-1's DA constraints are a lag-1 feature"
    assert (nyc["ce_hours_lag1"] == 24).all()
    assert (nyc["temp"] == 25.0).all(), "lead-2 weather qualifies, lead-1 does not"
    assert (nyc["rt"] == 80.0).all() and (nyc["da"] == 52.0).all()
    west = panel[panel["zone"] == "WEST"].set_index("hour")
    assert (nyc["da_lag1_spread_west"] == 51.0 - 31.0).all()
    assert west["lf"].isna().all()
    feats = feature_columns(panel)
    assert "rt" not in feats and "da" not in feats and "load_act" not in feats
    assert "zone_id" in feats


def test_trailing_quantiles_window_ends_two_days_back():
    # 70 days x 2 hours; day 68 has a huge error that must not enter day 69's quantiles
    e = np.zeros((70, 2))
    e[68, :] = 1e6
    e[:68, :] = np.tile(np.linspace(-1, 1, 68)[:, None], (1, 2))
    q = trailing_quantiles(e, window=56, quantiles=(0.5, 0.99), end_lag=2)
    assert np.isnan(q[56, 0])  # needs days 0..55 and then two more
    assert not np.isnan(q[57, 0])
    assert q[69, 1] < 2.0  # day 68's spike excluded (window is days 12..67)
    e2 = e.copy()
    e2[67, :] = 1e6
    q2 = trailing_quantiles(e2, window=56, quantiles=(0.5, 0.99), end_lag=2)
    assert q2[69, 1] > 1000.0  # day 67 is inside the window for day 69


def test_baseline_quantiles_shape_and_order():
    days = pd.date_range("2026-01-01", periods=90, freq="D")
    rng = np.random.default_rng(1)
    rows = []
    for d in days:
        for h in range(24):
            rt = 40 + 10 * rng.standard_normal()
            rows.append(
                {
                    "zone": "N.Y.C.",
                    "day": d,
                    "hour": h,
                    "interval_start": d + pd.Timedelta(hours=h),
                    "rt": rt,
                    "da": 40.0,
                    "rt_lag2": 40.0,
                }
            )
    panel = pd.DataFrame(rows)
    b = baseline_quantiles(panel, "persistence", window=28)
    last = b[b["day"] == days[-1]]
    qn = [qcol(q) for q in QUANTILES]
    assert last[qn].notna().all().all()
    assert (np.diff(last[qn].to_numpy(), axis=1) >= 0).all()
    assert b[b["day"] == days[20]][qn].isna().all().all()


def test_rearrange_sorts_rows():
    q = np.array([[3.0, 1.0, 2.0], [0.0, 0.0, -1.0]])
    out = rearrange(q)
    assert (np.diff(out, axis=1) >= 0).all()


def test_pinball_and_reliability():
    y = np.array([10.0, 20.0])
    assert np.allclose(E.pinball(y, np.array([8.0, 25.0]), 0.9), [1.8, 0.5])
    days = pd.to_datetime(["2026-01-01"] * 4)
    pred = pd.DataFrame({"zone": "WEST", "day": days, "hour": range(4), "rt": [1.0, 2.0, 3.0, 4.0]})
    for q in QUANTILES:
        pred[qcol(q)] = [10.0, 10.0, 10.0, 10.0] if q >= 0.5 else [0.0, 0.0, 0.0, 0.0]
    rel = E.reliability(pred)
    assert (rel.loc[rel["nominal"] >= 0.5, "empirical"] == 1.0).all()
    assert (rel.loc[rel["nominal"] < 0.5, "empirical"] == 0.0).all()
    scored = E.score_rows(pred)
    assert (scored["in90"] == 1.0).all()
    assert list(hour_block(pd.Series([0, 6, 13, 20]))) == [
        "night",
        "morning",
        "afternoon",
        "evening",
    ]
