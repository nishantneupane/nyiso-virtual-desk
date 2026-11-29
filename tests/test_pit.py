"""Point-in-time correctness on a synthetic operating day with deliberate traps."""

import pandas as pd
import pytest

from pjm_desk import clock
from pjm_desk.pit import LeakageError, build_information_set
from tests.conftest import et

DAY = "2026-07-15"
NODE = 51297  # PECO


def _lmp_rows(hours, node, lmp, publish):
    return pd.DataFrame(
        {
            "interval_start": hours,
            "node_id": node,
            "node_name": "PECO",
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
    cutoff = clock.da_close(DAY)  # 2026-07-14 10:30 ET

    # Load forecast: three vintages for the RTO; the 11:00 one is after the close and is a trap.
    for pub, val in (
        (et("2026-07-14 06:00"), 100.0),
        (et("2026-07-14 10:00"), 110.0),
        (et("2026-07-14 11:00"), 999.0),
    ):
        store.upsert(
            "load_forecast",
            pd.DataFrame(
                {"publish_time": pub, "interval_start": hours, "area": "RTO", "load_mw": val}
            ),
        )

    # Wind forecast: one good vintage, one trap.
    for pub, val in ((et("2026-07-14 09:30"), 3000.0), (et("2026-07-14 10:31"), -1.0)):
        store.upsert(
            "renewable_forecast",
            pd.DataFrame(
                {"publish_time": pub, "interval_start": hours, "kind": "wind", "forecast_mw": val}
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
                    "station": "PHL",
                    "variable": "temperature_2m",
                    "lead_days": lead,
                    "value": val,
                }
            )
    store.upsert("weather_forecast", pd.DataFrame(rows))

    # Outages for the operating day: the D-1 06:00 vintage is usable; the D 06:00 vintage is not.
    for pub, val in ((et("2026-07-14 06:00"), 5000.0), (et("2026-07-15 06:00"), 6000.0)):
        store.upsert(
            "gen_outages",
            pd.DataFrame(
                {
                    "publish_time": [pub],
                    "interval_start": [et("2026-07-15 00:00")],
                    "region": ["RTO"],
                    "planned_mw": [val / 2],
                    "maintenance_mw": [0.0],
                    "forced_mw": [val / 2],
                    "total_mw": [val],
                }
            ),
        )

    # Gas: with a 7-day lag the 07-07 print is public by the 07-14 close; 07-13 is not.
    gas = pd.DataFrame(
        {
            "trade_date": pd.to_datetime(["2026-07-06", "2026-07-07", "2026-07-13"]).date,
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
        _lmp_rows(clock.operating_day_hours("2026-07-14"), NODE, 40.0, et("2026-07-13 13:30")),
    )
    store.upsert("lmp_da_hourly", _lmp_rows(hours, NODE, 50.0, et("2026-07-14 13:30")))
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
    assert (wide["load_fcst_RTO"] == 110.0).all()
    assert (wide["wind_fcst_mw"] == 3000.0).all()
    assert (wide["outage_total_mw_RTO"] == 5000.0).all()
    assert (wide["gas_henry_hub_spot"] == 3.10).all()
    assert (wide[f"da_lmp_lag1@{NODE}"] == 40.0).all()
    assert (wide[f"rt_lmp_lag2@{NODE}"] == 35.0).all()
    # Weather: early hours may use the lead-1 vintage (issued before the close); midday must fall back to lead-2.
    assert wide.loc[et("2026-07-15 00:00"), "wx_PHL_temperature_2m"] == 30.0
    assert wide.loc[et("2026-07-15 12:00"), "wx_PHL_temperature_2m"] == 28.0
    assert wide.loc[et("2026-07-15 23:00"), "wx_PHL_temperature_2m"] == 28.0
    # The operating day's own DA price is never a feature.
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
