"""Point-in-time correctness on a synthetic operating day with deliberate traps.

The NYISO close is 05:00 ET on the day before, so every trap below is something that was
published between 05:00 on D-1 and the operating day itself.
"""

import pandas as pd
import pytest

from nyiso_desk import clock
from nyiso_desk.pit import LeakageError, build_information_set
from tests.conftest import et

DAY = "2026-07-15"
NODE = 61761  # N.Y.C.


def _lmp_rows(hours, node, lmp, publish):
    return pd.DataFrame(
        {
            "interval_start": hours,
            "node_id": node,
            "node_name": "N.Y.C.",
            "node_type": "ZONE",
            "lmp": lmp,
            "energy": lmp,
            "congestion": 0.0,
            "loss": 0.0,
            "publish_time": publish,
        }
    )


@pytest.fixture
def loaded(store):
    hours = clock.operating_day_hours(DAY)
    cutoff = clock.da_close(DAY)  # 2026-07-14 05:00 ET

    # Load forecast vintages: the 07:00 file on D-1 lands after the close and is a trap.
    for pub, val in (
        (et("2026-07-13 07:00"), 100.0),
        (et("2026-07-14 04:00"), 110.0),
        (et("2026-07-14 07:00"), 999.0),
    ):
        store.upsert(
            "load_forecast",
            pd.DataFrame(
                {"publish_time": pub, "interval_start": hours, "area": "NYISO", "load_mw": val}
            ),
        )

    # BTM solar forecast: one good vintage, one trap.
    for pub, val in ((et("2026-07-14 04:30"), 3000.0), (et("2026-07-14 07:55"), -1.0)):
        store.upsert(
            "renewable_forecast",
            pd.DataFrame(
                {
                    "publish_time": pub,
                    "interval_start": hours,
                    "kind": "btm_solar_SYSTEM",
                    "forecast_mw": val,
                }
            ),
        )

    # Weather: lead-1 and lead-2 vintages stamped the way the ingestor does (interval - lead + 6h).
    rows = []
    for lead, val in ((1, 30.0), (2, 28.0)):
        for h in hours:
            rows.append(
                {
                    "publish_time": h - pd.Timedelta(days=lead) + pd.Timedelta(hours=6),
                    "interval_start": h,
                    "station": "NYC",
                    "variable": "temperature_2m",
                    "lead_days": lead,
                    "value": val,
                }
            )
    store.upsert("weather_forecast", pd.DataFrame(rows))

    # Outage forecast for the operating day: the D-2 evening vintage is usable; D-1 evening is not.
    for pub, val in ((et("2026-07-13 20:15"), 5000.0), (et("2026-07-14 20:15"), 6000.0)):
        store.upsert(
            "gen_outages",
            pd.DataFrame(
                {
                    "publish_time": [pub],
                    "interval_start": [et("2026-07-15 00:00")],
                    "region": ["NYISO"],
                    "planned_mw": [float("nan")],
                    "maintenance_mw": [float("nan")],
                    "forced_mw": [float("nan")],
                    "total_mw": [val],
                }
            ),
        )

    # Gas: with a 7-day lag the 07-07 print (public 07-14 00:00 UTC) beats the close; 07-08 does not.
    gas = pd.DataFrame(
        {
            "trade_date": pd.to_datetime(["2026-07-06", "2026-07-07", "2026-07-08"]).date,
            "series": "henry_hub_spot",
            "price": [3.00, 3.10, 9.99],
        }
    )
    gas["publish_time"] = pd.to_datetime(gas["trade_date"]).dt.tz_localize("UTC") + pd.Timedelta(
        days=7
    )
    store.upsert("gas_daily", gas)

    # Prices: DA for D-1 (public), DA for D (outcome, not public), RT hourly for D-2 (public), RT 5-min for D (outcome).
    store.upsert(
        "lmp_da_hourly",
        _lmp_rows(clock.operating_day_hours("2026-07-14"), NODE, 40.0, et("2026-07-13 11:00")),
    )
    store.upsert("lmp_da_hourly", _lmp_rows(hours, NODE, 50.0, et("2026-07-14 11:00")))
    store.upsert(
        "lmp_rt_hourly",
        _lmp_rows(
            clock.operating_day_hours("2026-07-13"),
            NODE,
            35.0,
            clock.operating_day_hours("2026-07-13") + pd.Timedelta(minutes=75),
        ),
    )
    five = pd.date_range(hours[0], hours[-1] + pd.Timedelta(minutes=55), freq="5min")
    store.upsert(
        "lmp_rt_5min",
        _lmp_rows(five, NODE, [60.0, 80.0] * (len(five) // 2), five + pd.Timedelta(minutes=10)),
    )
    return store, hours, cutoff


def test_information_set_picks_latest_public_vintages(loaded):
    store, _hours, cutoff = loaded
    info = build_information_set(store, DAY)
    info.audit()
    assert info.cutoff == cutoff
    wide = info.wide()
    assert (wide["load_fcst_NYISO"] == 110.0).all()
    assert (wide["btm_solar_SYSTEM_fcst_mw"] == 3000.0).all()
    assert (wide["outage_total_mw_NYISO"] == 5000.0).all()
    assert (wide["gas_henry_hub_spot"] == 3.10).all()
    assert (wide[f"da_lmp_lag1@{NODE}"] == 40.0).all()
    assert (wide[f"rt_lmp_lag2@{NODE}"] == 35.0).all()
    # With an 05:00 close the lead-1 weather run never qualifies; every hour falls back to lead 2.
    assert (wide["wx_NYC_temperature_2m"] == 28.0).all()
    assert not info.features["feature"].str.startswith("da_lmp_lag0").any()
    assert (info.features["publish_time"] <= cutoff).all()


def test_outcomes_align_to_hours(loaded):
    store, _hours, _ = loaded
    info = build_information_set(store, DAY)
    out = info.outcomes
    assert len(out) == 24
    assert (out["da_lmp"] == 50.0).all()
    assert (out["rt_lmp"] == 70.0).all()
    assert (out["n_rt_intervals"] == 12).all()


def test_audit_catches_a_leak(loaded):
    store, _hours, cutoff = loaded
    info = build_information_set(store, DAY)
    leak = info.features.iloc[[0]].copy()
    leak["publish_time"] = cutoff + pd.Timedelta(minutes=1)
    info.features = pd.concat([info.features, leak], ignore_index=True)
    with pytest.raises(LeakageError):
        info.audit()
