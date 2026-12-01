"""Week 4 research helpers on synthetic frames; no network, in-memory store."""

import pandas as pd

from nyiso_desk.research import congestion as C
from tests.conftest import et


def test_classify_facility_groups_the_names_a_trader_uses():
    assert C.classify_facility("CENTRAL EAST - VC") == "Central East"
    assert C.classify_facility("SCH - NE - NY") == "External schedules"
    assert C.classify_facility("DUNWODIE 345 SHORE_RD 345 1") == "Dunwoodie-Sprain Brook 345 kV"
    assert C.classify_facility("LAKSUCSS 138 SHORE_RD 138 1") == "Long Island"
    assert C.classify_facility("SPR/DUN-SOUTH") == "Dunwoodie-Sprain Brook 345 kV"
    assert C.classify_facility("FRESHKLS 138 WILLWBRK 138 1") == "New York City"
    assert C.classify_facility("VNWAGNER 345 LEEDS    345 1") == "Lower Hudson Valley"
    assert C.classify_facility("FALCONER 115 MOONROAD 115 2") == "Upstate"


def _components(hours, zone, da, rt, cong_da, cong_rt):
    return pd.DataFrame(
        {
            "interval_start": hours,
            "zone": zone,
            "da": da,
            "rt": rt,
            "energy_da": 30.0,
            "energy_rt": 35.0,
            "cong_da": cong_da,
            "cong_rt": cong_rt,
            "loss_da": da - 30.0 - cong_da,
            "loss_rt": rt - 35.0 - cong_rt,
        }
    )


def test_pair_spread_is_congestion_plus_loss_and_dart_is_the_paired_pnl():
    hours = pd.date_range(et("2026-07-01 00:00"), periods=3, freq="h")
    df = pd.concat(
        [
            _components(hours, "N.Y.C.", 50.0, 80.0, 15.0, 40.0),
            _components(hours, "HUD VL", 40.0, 45.0, 8.0, 9.0),
        ],
        ignore_index=True,
    )
    sp = C.pair_spread(df, "N.Y.C.", "HUD VL")
    assert len(sp) == 3
    assert (sp["spread_da"] == 10.0).all()
    assert (sp["spread_rt"] == 35.0).all()
    assert (sp["cong_da"] + sp["loss_da"] == sp["spread_da"]).all()
    assert (sp["dart"] == -25.0).all()  # sold DA in the city, bought DA in G: lost 25
    s = C.spread_summary(sp)
    assert s.loc[0, "cong_share_da"] == 0.7


def test_interface_hourly_drops_9999_sentinels_and_computes_utilisation(store):
    t0 = et("2026-11-05 10:00")
    rows = []
    for i in range(12):
        rows.append(
            {
                "interval_start": t0 + pd.Timedelta(minutes=5 * i),
                "interface": "CENTRAL EAST - VC",
                "point_id": 23330,
                "flow_mw": 2850.0,
                "pos_limit_mw": 3000.0,
                "neg_limit_mw": -9999.0,
                "publish_time": t0 + pd.Timedelta(minutes=5 * i + 10),
            }
        )
        rows.append(
            {
                "interval_start": t0 + pd.Timedelta(minutes=5 * i),
                "interface": "WEST CENTRAL",
                "point_id": 23312,
                "flow_mw": 200.0,
                "pos_limit_mw": 9999.0,
                "neg_limit_mw": -9999.0,
                "publish_time": t0 + pd.Timedelta(minutes=5 * i + 10),
            }
        )
    store.upsert("interface_flows_5min", pd.DataFrame(rows))
    h = C.interface_hourly(store, "2026-11-05", "2026-11-06", ("CENTRAL EAST - VC", "WEST CENTRAL"))
    ce = h[h["interface"] == "CENTRAL EAST - VC"].iloc[0]
    wc = h[h["interface"] == "WEST CENTRAL"].iloc[0]
    assert ce["n_intervals"] == 12 and ce["util"] == 0.95
    assert pd.isna(ce["neg_limit_mw"])
    assert pd.isna(wc["pos_limit_mw"]) and pd.isna(wc["util"])
    m = C.interface_monthly(h)
    assert m.loc[m["interface"] == "CENTRAL EAST - VC", "hours_ge95"].item() == 1


def test_binding_summary_counts_rt_rows_as_twelfths_of_an_hour(store):
    t0 = et("2026-11-05 10:00")
    rt = pd.DataFrame(
        {
            "interval_start": [t0 + pd.Timedelta(minutes=5 * i) for i in range(18)],
            "monitored_facility": "CENTRAL EAST - VC",
            "contingency_facility": "BASE CASE",
            "shadow_price": [-20.0] * 18,
            "publish_time": [t0 + pd.Timedelta(minutes=5 * i + 10) for i in range(18)],
        }
    )
    store.upsert("constraints_rt_5min", rt)
    s = C.binding_summary(store, "2026-11-05", "2026-11-06", "rt")
    assert s.loc[0, "hours"] == 1.5
    assert s.loc[0, "mean_abs_sp"] == 20.0 and s.loc[0, "group"] == "Central East"
    bh = C.binding_hours(store, "2026-11-05", "2026-11-06", "CENTRAL EAST%", "rt")
    assert sorted(bh["n_rows"]) == [6, 12]


def test_spread_by_binding_state_splits_hours_on_da_and_rt_flags():
    hours = pd.date_range(et("2026-07-01 00:00"), periods=4, freq="h")
    sp = pd.DataFrame(
        {
            "interval_start": hours,
            "spread_da": [20.0, 20.0, 5.0, 5.0],
            "spread_rt": [5.0, 30.0, 5.0, 40.0],
        }
    )
    sp["dart"] = sp["spread_da"] - sp["spread_rt"]
    da_hours = pd.DataFrame({"interval_start": hours[:2], "n_rows": 1})
    rt_hours = pd.DataFrame({"interval_start": [hours[1], hours[3]], "n_rows": [12, 3]})
    out = C.spread_by_binding_state(sp, da_hours, rt_hours, rt_min_rows=6)
    both = out[(out["bind_da"]) & (out["bind_rt"])].iloc[0]
    da_only = out[(out["bind_da"]) & (~out["bind_rt"])].iloc[0]
    assert both["hours"] == 1 and both["dart_mean"] == -10.0
    assert da_only["hours"] == 1 and da_only["dart_mean"] == 15.0
    assert out["hours"].sum() == 4  # hour 3 bound in only 3 of 12 intervals: not RT-binding
