"""Monthly resume: a month with its last day present but a hole in the middle is not complete."""

import pandas as pd

from nyiso_desk.ingest.nyiso import NYISOIngestor
from tests.conftest import et


def _rows(days):
    rows = []
    for d in days:
        for h in range(24):
            ts = et(f"2026-10-{d:02d} 00:00") + pd.Timedelta(hours=h)
            rows.append(
                {
                    "interval_start": ts,
                    "node_id": 61761,
                    "node_name": "N.Y.C.",
                    "node_type": "ZONE",
                    "lmp": 30.0,
                    "energy": 28.0,
                    "congestion": 1.0,
                    "loss": 1.0,
                    "publish_time": ts,
                }
            )
    return pd.DataFrame(rows)


def test_month_with_a_hole_is_not_complete(store, settings):
    ing = NYISOIngestor(store, settings)
    lo = et("2026-10-01 00:00").tz_convert("UTC")
    hi = et("2026-11-01 00:00").tz_convert("UTC")
    store.upsert("lmp_da_hourly", _rows([1, 2, 31]))
    assert not ing._chunk_complete("lmp_da_hourly", "interval_start", lo, hi)
    store.upsert("lmp_da_hourly", _rows(range(3, 31)))
    assert ing._chunk_complete("lmp_da_hourly", "interval_start", lo, hi)
