"""P-59 and P-30 transforms on frames shaped like the NYISO CSVs; no network."""

import pandas as pd

from nyiso_desk.ingest.nyiso_reports import ReportsIngestor
from tests.conftest import et


def test_zonal_bid_load_uses_the_zone_column_on_the_fall_back_day(store, settings):
    ing = ReportsIngestor(store, settings)
    raw = pd.DataFrame(
        {
            "Time Stamp": ["11/01/2026 01:00:00", "11/01/2026 01:00:00", "11/01/2026 02:00:00"],
            "Time Zone": ["EDT", "EST", "EST"],
            "Name": ["N.Y.C.", "N.Y.C.", "N.Y.C."],
            "PTID": [61761] * 3,
            "Energy Bid Load": [5000, 4900, 4800],
            "Bilateral Load": [100, 100, 100],
            "Price Cap Load": [0, 0, 0],
            "Virtual Load": [300, 310, 320],
            "Virtual Supply": [-400, -410, -420],
        }
    )
    out = ing.zonal_bid_load_frame(raw)
    assert len(out) == 3
    assert out["interval_start"].is_unique
    assert (out["virtual_supply_mw"] > 0).all()
    utc = out["interval_start"].dt.tz_convert("UTC").dt.hour.tolist()
    assert utc == [5, 6, 7]  # 01:00 EDT, 01:00 EST, 02:00 EST
    assert (out["publish_time"].dt.tz_convert("America/New_York") == et("2026-10-31 11:00")).all()
    store.upsert("virtual_zonal_hourly", out)
    assert store.count_where("virtual_zonal_hourly", "area = 'N.Y.C.'") == 3


def test_dam_energy_report_second_copy_of_repeated_hour_is_standard_time(store, settings):
    ing = ReportsIngestor(store, settings)
    raw = pd.DataFrame(
        {
            "Date Hour": [
                "11/01/2026 00:00",
                "11/01/2026 01:00",
                "11/01/2026 01:00",
                "11/01/2026 02:00",
            ],
            "NYISO Load Forecast": [14000.0] * 4,
            "Total Load Offered": [16000.0] * 4,
            "Total Load Scheduled": [15000.0] * 4,
            "Virtual Loads Offered": [1300.0] * 4,
            "Virtual Loads Scheduled": [900.0] * 4,
            "Virtual Supply Offered": [1400.0] * 4,
            "Virtual Supply Scheduled": [1000.0] * 4,
        }
    )
    out = ing.dam_energy_frame(raw)
    assert out["interval_start"].is_unique
    hours = out["interval_start"].dt.tz_convert("UTC").dt.hour.tolist()
    assert hours == [4, 5, 6, 7]  # 00 EDT, 01 EDT, 01 EST, 02 EST
    assert out["virtual_supply_scheduled_mw"].eq(1000.0).all()
    assert out["gen_offered_mw"].isna().all()  # column absent in the frame stays NULL
    store.upsert("dam_energy_hourly", out)
    assert store.count_where("dam_energy_hourly", "1=1") == 4
