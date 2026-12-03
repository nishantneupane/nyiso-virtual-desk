"""Note C: the line's states and outages, the Zone J panel, and the before-and-after cuts."""

import numpy as np
import pandas as pd
import pytest

from nyiso_desk.research import chpe as X
from tests.conftest import et

ZONES = {"N.Y.C.": 61761, "HUD VL": 61758, "WEST": 61752}


def _flows(day: str, flow: float, limit: float) -> list[dict]:
    t0 = et(f"{day} 00:00")
    rows = []
    for i in range(24 * 12):
        ts = t0 + pd.Timedelta(minutes=5 * i)
        rows.append(
            {
                "interval_start": ts,
                "interface": X.CHPE,
                "point_id": 1,
                "flow_mw": flow,
                "pos_limit_mw": limit,
                "neg_limit_mw": -limit,
                "publish_time": ts + pd.Timedelta(minutes=10),
            }
        )
    return rows


def _prices(day: str, j_cong_rt: float) -> tuple[list[dict], list[dict], list[dict]]:
    """Energy 30 everywhere; J carries +5 DA congestion and the given RT congestion; G +1."""
    t0 = et(f"{day} 00:00")
    da, rt, load = [], [], []
    for h in range(24):
        ts = t0 + pd.Timedelta(hours=h)
        for zone, nid in ZONES.items():
            cd = {"N.Y.C.": 5.0, "HUD VL": 1.0, "WEST": 0.0}[zone]
            cr = {"N.Y.C.": j_cong_rt, "HUD VL": 1.0, "WEST": 0.0}[zone]
            for rows, cong in ((da, cd), (rt, cr)):
                rows.append(
                    {
                        "interval_start": ts,
                        "node_id": nid,
                        "node_name": zone,
                        "node_type": "ZONE",
                        "lmp": 30.0 + cong + 0.5,
                        "energy": 30.0,
                        "congestion": cong,
                        "loss": 0.5,
                        "publish_time": ts,
                    }
                )
        for area, mw in (("N.Y.C.", 5500.0 + 100 * h), ("NYISO", 18000.0)):
            load.append(
                {
                    "interval_start": ts,
                    "area": area,
                    "load_mw": mw,
                    "is_verified": True,
                    "publish_time": ts,
                }
            )
    return da, rt, load


def _fill(store):
    # Three days of the line: idle with the limit posted, full, out (limit zero).
    flows = _flows("2026-06-01", 0.0, 1250.0) + _flows("2026-06-02", 1250.0, 1250.0)
    flows += _flows("2026-06-03", 0.0, 0.0)
    store.upsert("interface_flows_5min", pd.DataFrame(flows))
    da, rt, load = [], [], []
    for day, cong in (("2025-06-02", 2.0), ("2026-06-01", 4.0), ("2026-06-02", 1.0)):
        d, r, ld = _prices(day, cong)
        da += d
        rt += r
        load += ld
    store.upsert("lmp_da_hourly", pd.DataFrame(da))
    store.upsert("lmp_rt_hourly", pd.DataFrame(rt))
    store.upsert("load_actual_hourly", pd.DataFrame(load))


def test_flow_state_thresholds():
    flow = pd.Series([0.0, 50.0, 600.0, 1250.0, 0.0])
    limit = pd.Series([1250.0, 1250.0, 1250.0, 1250.0, 0.0])
    assert list(X.flow_state(flow, limit)) == ["idle", "idle", "part", "full", "out"]


def test_line_tables_and_outage_windows(store):
    _fill(store)
    h = X.chpe_hourly(store, "2026-06-01", "2026-06-04")
    assert len(h) == 72
    assert h["state"].value_counts().to_dict() == {"idle": 24, "full": 24, "out": 24}
    m = X.chpe_monthly(h).iloc[0]
    assert m["hours"] == 72 and m["hours_full"] == 24 and m["hours_out"] == 24
    assert m["gwh"] == pytest.approx(30.0) and m["capacity_factor"] == pytest.approx(1 / 3)
    assert m["limit_hours_posted"] == 48
    o = X.outage_windows(h)
    assert len(o) == 1
    assert o.loc[0, "start"] == et("2026-06-03 00:00") and o.loc[0, "hours"] == 24
    # A gap before the first full hour is commissioning, not an outage.
    assert X.outage_windows(h[h["state"] != "full"]).empty
    d = X.chpe_daily(h)
    assert list(d["hours_full"]) == [0, 24, 0]
    by_hour = X.chpe_by_hour(h)
    assert len(by_hour) == 24 and by_hour["p_full"].eq(1 / 3).all()


def test_zone_j_panel_spreads_states_and_cuts(store):
    _fill(store)
    w = X.Windows(et("2026-06-01"), et("2026-06-04"))
    panel = X.label_windows(X.zone_j_panel(store, "2025-06-01", "2026-06-04"), w)
    assert len(panel) == 72
    assert (panel["jg_da"] == 4.0).all()  # 5 - 1 congestion, loss cancels
    assert (panel["ja_da"] == 5.0).all()
    assert panel["state"].value_counts().to_dict() == {"before": 24, "idle": 24, "full": 24}
    assert panel["window"].value_counts().to_dict() == {"before": 24, "after": 48}
    assert set(panel["load_bin"].astype(str)) == {"5,000-6,000", "6,000-7,000", "7,000-8,000"}
    mt = X.monthly_table(panel)
    assert list(mt["month"]) == [pd.Timestamp("2025-06-01"), pd.Timestamp("2026-06-01")]
    assert np.isnan(mt.loc[0, "chpe_cf"]) and mt.loc[1, "chpe_cf"] == 0.5
    assert mt.loc[1, "hours_full"] == 24
    pt = X.period_table(panel, w).set_index("period")
    assert pt.loc["after, Jun 2026", "hours"] == 48
    assert pt.loc["after, Jun 2026", "cong_rt"] == 2.5  # mean of 4 and 1
    assert pt.loc["after, line at full output", "cong_rt"] == 1.0
    assert pt.loc["after, limit posted and line idle", "cong_rt"] == 4.0
    assert pt.loc["same months before, Jun 2025", "cong_rt"] == 2.0
    lm = X.load_matched(panel)
    row = lm[(lm["load_bin"] == "6,000-7,000") & (lm["window"] == "after")].iloc[0]
    assert row["hours"] == 20 and row["jg_rt"] == 1.5  # 2.5 - 1.0
    assert X.load_matched(panel, (15, 21))["hours"].sum() == 21
    st = X.by_state(panel).set_index("state")
    assert st.loc["full", "chpe_mw"] == 1250.0 and st.loc["idle", "chpe_mw"] == 0.0
    hp = X.hour_profile(panel)
    assert len(hp) == 24 and hp["chpe_mw"].eq(625.0).all()
    assert hp["cong_rt_before"].eq(2.0).all() and hp["cong_rt_after"].eq(2.5).all()


def test_period_table_isolates_a_week_long_outage():
    hours = pd.date_range(et("2026-05-01"), et("2026-06-01"), freq="h", inclusive="left")
    n = len(hours)
    panel = pd.DataFrame(
        {
            "interval_start": hours,
            "da": 40.0,
            "rt": 38.0,
            "dart": 2.0,
            "cong_da": 1.0,
            "cong_rt": 0.0,
            "jg_da": 1.0,
            "jg_rt": 1.0,
            "ja_da": 5.0,
            "ja_rt": 5.0,
            "nyc_load": 6000.0,
            "chpe_mw": 0.0,
            "state": "idle",
        }
    )
    out = (hours >= et("2026-05-10")) & (hours < et("2026-05-20"))
    panel.loc[out, ["state", "cong_rt"]] = ["out", 10.0]
    outages = pd.DataFrame(
        {"start": [et("2026-05-10")], "end": [et("2026-05-20")], "hours": [240], "days": [10.0]}
    )
    pt = X.period_table(panel, X.Windows(et("2026-05-01"), et("2026-06-01")), outages)
    pt = pt.set_index("period")
    assert pt.loc["outage, 10 - 19 May 2026", "hours"] == 240
    assert pt.loc["outage, 10 - 19 May 2026", "cong_rt"] == 10.0
    assert pt.loc["after, excluding the outage 10 - 19 May 2026", "hours"] == n - 240
    assert pt.loc["after, excluding the outage 10 - 19 May 2026", "cong_rt"] == 0.0
    assert pt.loc["same days before, 10 - 19 May 2025", "hours"] == 0
